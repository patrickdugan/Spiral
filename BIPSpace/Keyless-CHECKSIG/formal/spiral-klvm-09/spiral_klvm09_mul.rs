//! Isolated arithmetic differential replay on the locked Circle dependency graph.
use bitcoin::ScriptBuf;
use bitcoin_circle_stark::dsl::primitives::m31::M31Var;
use bitcoin_script_dsl::{bvar::AllocVar,compiler::Compiler,constraint_system::ConstraintSystem};
use bitcoin_scriptexec::execute_script_with_witness;
use rust_bitcoin_m31::{m31_mul,m31_to_bits};
use stwo_prover::core::fields::m31::M31;
use serde_json::{json,Value};
use sha2::{Digest,Sha256};
use std::{env,fs};

fn bytes(v:&Value)->Vec<Vec<u8>> {
    v.as_array().unwrap().iter().map(|x|hex::decode(x.as_str().unwrap()).unwrap()).collect()
}
fn compile_mul(a:u32,b:u32)->ScriptBuf {
    let cs=ConstraintSystem::new_ref();
    let av=M31Var::new_program_input(&cs,M31::from_u32_unchecked(a)).unwrap();
    let bv=M31Var::new_program_input(&cs,M31::from_u32_unchecked(b)).unwrap();
    let out=&av*&bv;
    cs.set_program_output(&out).unwrap();
    let p=Compiler::compile(cs).unwrap();
    assert!(p.hint.is_empty());
    assert_eq!(p.input.len(),2);
    p.script
}
fn hash(s:&ScriptBuf)->String {hex::encode(Sha256::digest(s.as_bytes()))}

#[test]
fn replay_multiplication(){
    let raw=fs::read(env::var("SPIRAL_MUL_CORPUS").unwrap()).unwrap();
    let f:Value=serde_json::from_slice(&raw).unwrap();
    assert_eq!(f["schema"],"spiral-klvm09-corpus-v1");
    let p=f["modulus"].as_u64().unwrap();
    assert_eq!(p,2147483647);
    let gadget=m31_mul();
    let compiled=compile_mul(0,0);
    assert_eq!(compiled.as_bytes(),compile_mul(123,456).as_bytes());
    let mut standalone_peak=0usize;
    let mut compiled_peak=0usize;
    let products=f["products"].as_array().unwrap();
    assert_eq!(products.len(),8633);
    for (i,r) in products.iter().enumerate(){
        let a=r["a"].as_u64().unwrap();
        let b=r["b"].as_u64().unwrap();
        assert!(a<p && b<p);
        assert_eq!(r["expected"].as_u64().unwrap(),a*b%p);
        let input=bytes(&r["input"]);
        let output=bytes(&r["output"]);
        let prefix=vec![b"opaque".to_vec(),vec![0]];
        let mut initial=prefix.clone();initial.extend(input.clone());
        let mut expected=prefix.clone();expected.extend(output.clone());
        let x=execute_script_with_witness(gadget.clone(),initial);
        assert!(x.error.is_none(),"standalone case {} {:?}",i,x.error);
        assert!(x.remaining_script.is_empty());
        assert_eq!(x.final_stack.0.to_u8_array(),expected,"standalone case {}",i);
        standalone_peak=standalone_peak.max(x.stats.max_nb_stack_items-prefix.len());
        let y=execute_script_with_witness(compiled.clone(),input);
        assert!(y.error.is_none(),"compiled case {} {:?}",i,y.error);
        assert!(y.remaining_script.is_empty());
        assert_eq!(y.final_stack.0.to_u8_array(),output,"compiled case {}",i);
        compiled_peak=compiled_peak.max(y.stats.max_nb_stack_items);
    }
    let bit_gadget=m31_to_bits();
    let bits=f["bits"].as_array().unwrap();
    assert_eq!(bits.len(),8213);
    let mut bit_peak=0usize;
    for (i,r) in bits.iter().enumerate(){
        let prefix=vec![b"opaque".to_vec()];
        let mut initial=prefix.clone();initial.extend(bytes(&r["input"]));
        let mut expected=prefix.clone();expected.extend(bytes(&r["output"]));
        let x=execute_script_with_witness(bit_gadget.clone(),initial);
        assert!(x.error.is_none(),"bit case {} {:?}",i,x.error);
        assert!(x.remaining_script.is_empty());
        assert_eq!(x.final_stack.0.to_u8_array(),expected,"bit case {}",i);
        bit_peak=bit_peak.max(x.stats.max_nb_stack_items-prefix.len());
    }
    let receipt=json!({"schema":"spiral-klvm09-native-v1",
        "corpus_sha256":hex::encode(Sha256::digest(&raw)),
        "standalone_matches":products.len(),"compiled_matches":products.len(),
        "bit_matches":bits.len(),"mismatches":0,
        "standalone_bytes":gadget.len(),"standalone_sha256":hash(&gadget),
        "compiled_bytes":compiled.len(),"compiled_sha256":hash(&compiled),
        "bit_bytes":bit_gadget.len(),"bit_sha256":hash(&bit_gadget),
        "standalone_peak_excluding_opaque_suffix":standalone_peak,
        "compiled_peak":compiled_peak,"bit_peak_excluding_opaque_suffix":bit_peak,
        "compiled_shape_equal_on_two_assignments":true,
        "native_executed":true,"bitcoin_core_executed":false,
        "scope":"canonical inputs; locked direct Rust interpreter; actual scalar gadget and compiled DSL trace"});
    fs::write(env::var("SPIRAL_MUL_RECEIPT").unwrap(),serde_json::to_string_pretty(&receipt).unwrap()+"\n").unwrap();
}

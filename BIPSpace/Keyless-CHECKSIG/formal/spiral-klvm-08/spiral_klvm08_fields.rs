//! Isolated finite arithmetic and DSL compilation audit.
use bitcoin::ScriptBuf;
use bitcoin_circle_stark::dsl::primitives::{cm31::CM31Var,qm31::QM31Var};
use bitcoin_script_dsl::{bvar::AllocVar,compiler::Compiler,constraint_system::ConstraintSystem};
use bitcoin_scriptexec::execute_script_with_witness;
use rust_bitcoin_m31::{cm31_add,cm31_sub,cm31_neg,qm31_add,qm31_sub,qm31_neg};
use stwo_prover::core::fields::{m31::M31,cm31::CM31,qm31::QM31};
use serde_json::{json,Value};
use sha2::{Digest,Sha256};
use std::{env,fs};

fn bytes(v:&Value)->Vec<Vec<u8>> {
    v.as_array().unwrap().iter().map(|x|hex::decode(x.as_str().unwrap()).unwrap()).collect()
}
fn cm(v:&[u32])->CM31 {
    CM31::from_m31(M31::from_u32_unchecked(v[0]),M31::from_u32_unchecked(v[1]))
}
fn qm(v:&[u32])->QM31 {QM31(cm(&v[..2]),cm(&v[2..]))}
fn compiled(kind:&str,op:&str,a:&[u32],b:&[u32])->ScriptBuf {
    let cs=ConstraintSystem::new_ref();
    if kind=="cm31" {
        let av=CM31Var::new_program_input(&cs,cm(a)).unwrap();
        let out=if op=="neg" {-&av} else {
            let bv=CM31Var::new_program_input(&cs,cm(b)).unwrap();
            if op=="add" {&av+&bv} else {&av-&bv}
        };
        cs.set_program_output(&out).unwrap();
    } else {
        let av=QM31Var::new_program_input(&cs,qm(a)).unwrap();
        let out=if op=="neg" {-&av} else {
            let bv=QM31Var::new_program_input(&cs,qm(b)).unwrap();
            if op=="add" {&av+&bv} else {&av-&bv}
        };
        cs.set_program_output(&out).unwrap();
    }
    let p=Compiler::compile(cs).unwrap();
    assert!(p.hint.is_empty());
    assert_eq!(p.input.len(),a.len()+if op=="neg"{0}else{b.len()});
    p.script
}
fn hash(s:&ScriptBuf)->String {hex::encode(Sha256::digest(s.as_bytes()))}

#[test]
fn replay_extension_fields(){
    let raw=fs::read(env::var("SPIRAL_FIELDS_CORPUS").unwrap()).unwrap();
    let fixture:Value=serde_json::from_slice(&raw).unwrap();
    assert_eq!(fixture["schema"],"spiral-klvm08-corpus-v1");
    let p=fixture["modulus"].as_u64().unwrap();
    assert_eq!(p,2147483647);
    let rows=fixture["rows"].as_array().unwrap();
    assert_eq!(rows.len(),19518);
    let mut results=Vec::new();
    for (kind,op,width,standalone,n) in [
        ("cm31","add",2,cm31_add(),1105usize),("cm31","sub",2,cm31_sub(),1105),
        ("cm31","neg",2,cm31_neg(),1033),("qm31","add",4,qm31_add(),7585),
        ("qm31","sub",4,qm31_sub(),7585),("qm31","neg",4,qm31_neg(),1105)] {
        // Freeze the compiler output from two distinct canonical host
        // assignments; replay it with all corpus inputs as runtime data.
        let zero=vec![0u32;width];
        let a:Vec<u32>=(1..=width as u32).collect();
        let b:Vec<u32>=(11..11+width as u32).collect();
        let script=compiled(kind,op,&zero,&zero);
        assert_eq!(script.as_bytes(),compiled(kind,op,&a,&b).as_bytes());
        let mut count=0usize;
        let mut peak_gadget=0usize;
        let mut peak_compiler=0usize;
        for row in rows.iter().filter(|r|r["kind"]==kind && r["op"]==op) {
            let av:Vec<u64>=row["a"].as_array().unwrap().iter().map(|x|x.as_u64().unwrap()).collect();
            assert_eq!(av.len(),width);
            let bv:Vec<u64>=if op=="neg"{vec![0;width]}else{row["b"].as_array().unwrap().iter().map(|x|x.as_u64().unwrap()).collect()};
            assert_eq!(bv.len(),width);
            let want:Vec<u64>=av.iter().zip(&bv).map(|(&x,&y)|{
                assert!(x<p && y<p);
                match op {"add"=>(x+y)%p,"sub"=>(x+p-y)%p,_=>(p-x)%p}
            }).collect();
            assert_eq!(row["expected"],json!(want));
            let input=bytes(&row["input"]);
            let output=bytes(&row["output"]);
            let prefix=vec![b"opaque".to_vec(),vec![0]];
            let mut initial=prefix.clone();initial.extend(input.clone());
            let mut expected=prefix.clone();expected.extend(output.clone());
            let native=execute_script_with_witness(standalone.clone(),initial);
            assert!(native.error.is_none(),"gadget {} {} {} {:?}",kind,op,count,native.error);
            assert!(native.remaining_script.is_empty());
            assert_eq!(native.final_stack.0.to_u8_array(),expected,"gadget {} {} {}",kind,op,count);
            peak_gadget=peak_gadget.max(native.stats.max_nb_stack_items-prefix.len());
            let dsl=execute_script_with_witness(script.clone(),input);
            assert!(dsl.error.is_none(),"DSL {} {} {} {:?}",kind,op,count,dsl.error);
            assert!(dsl.remaining_script.is_empty());
            assert_eq!(dsl.final_stack.0.to_u8_array(),output,"DSL {} {} {}",kind,op,count);
            peak_compiler=peak_compiler.max(dsl.stats.max_nb_stack_items);
            count+=1;
        }
        assert_eq!(count,n);
        results.push(json!({"kind":kind,"op":op,"cases":count,
            "gadget_bytes":standalone.len(),"gadget_sha256":hash(&standalone),
            "compiled_bytes":script.len(),"compiled_sha256":hash(&script),
            "gadget_peak_excluding_opaque_suffix":peak_gadget,
            "compiled_peak":peak_compiler,
            "compiled_shape_equal_on_two_assignments":true,"mismatches":0}));
    }
    let receipt=json!({"schema":"spiral-klvm08-native-v1",
        "corpus_sha256":hex::encode(Sha256::digest(&raw)),
        "cases":rows.len(),"standalone_matches":rows.len(),"compiled_matches":rows.len(),
        "results":results,"native_executed":true,"bitcoin_core_executed":false,
        "scope":"canonical field inputs; isolated standalone gadgets and actual compiled additive DSL traces"});
    fs::write(env::var("SPIRAL_FIELDS_RECEIPT").unwrap(),serde_json::to_string_pretty(&receipt).unwrap()+"\n").unwrap();
}

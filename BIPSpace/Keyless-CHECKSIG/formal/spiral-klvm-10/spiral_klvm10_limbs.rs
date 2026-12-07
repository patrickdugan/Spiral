//! Locked finite, canonical-input arithmetic comparison.
use bitcoin::script::write_scriptint;
use bitcoin_circle_stark::dsl::primitives::{m31::M31Var,table::TableVar};
use bitcoin_script_dsl::{bvar::AllocVar,compiler::{Compiler,CompiledProgram},
    constraint_system::{ConstraintSystem,Element}};
use bitcoin_scriptexec::execute_script_with_witness;
use stwo_prover::core::fields::m31::M31;
use serde_json::{json,Value};
use sha2::{Digest,Sha256};
use std::{env,fs};

fn num(v:i32)->Vec<u8>{
    let mut b=[0u8;8];
    let n=write_scriptint(&mut b,v as i64);
    b[..n].to_vec()
}
fn elements(v:&[Element])->Vec<Vec<u8>>{
    v.iter().map(|x|match x{Element::Num(n)=>num(*n),Element::Str(s)=>s.clone()}).collect()
}
fn bytes(v:&Value)->Vec<Vec<u8>>{
    v.as_array().unwrap().iter().map(|x|hex::decode(x.as_str().unwrap()).unwrap()).collect()
}
fn compile(pairs:&[(u32,u32)],table:bool)->CompiledProgram{
    let cs=ConstraintSystem::new_ref();
    let inputs:Vec<_>=pairs.iter().map(|&(a,b)|(
        M31Var::new_program_input(&cs,M31::from_u32_unchecked(a)).unwrap(),
        M31Var::new_program_input(&cs,M31::from_u32_unchecked(b)).unwrap()
    )).collect();
    let t=if table{Some(TableVar::new_constant(&cs,()).unwrap())}else{None};
    let out:Vec<_>=inputs.iter().map(|(a,b)|match &t{Some(t)=>a*(t,b),None=>a*b}).collect();
    for v in &out{cs.set_program_output(v).unwrap();}
    Compiler::compile(cs).unwrap()
}
fn group(rows:&[Value],indices:&Value)->(Vec<(u32,u32)>,Vec<Vec<u8>>,Vec<Vec<u8>>,Vec<Vec<u8>>){
    let mut pairs=Vec::new();
    let mut hints=Vec::new();
    let mut inputs=Vec::new();
    let mut outputs=Vec::new();
    for i in indices.as_array().unwrap(){
        let r=&rows[i.as_u64().unwrap() as usize];
        let a=r["a"].as_u64().unwrap();
        let b=r["b"].as_u64().unwrap();
        assert!(a<2147483647 && b<2147483647);
        assert_eq!(r["expected"].as_u64().unwrap(),a*b%2147483647);
        pairs.push((a as u32,b as u32));
        hints.extend(bytes(&r["hints"]));
        inputs.extend(bytes(&r["input"]));
        outputs.extend(bytes(&r["output"]));
    }
    (pairs,hints,inputs,outputs)
}

#[test]
fn replay_table_and_ordinary(){
    let raw=fs::read(env::var("SPIRAL_LIMB_CORPUS").unwrap()).unwrap();
    let f:Value=serde_json::from_slice(&raw).unwrap();
    assert_eq!(f["schema"],"spiral-klvm10-corpus-v1");
    let rows=f["rows"].as_array().unwrap();
    assert_eq!(rows.len(),8633);
    let mut results=Vec::new();
    let mut products=0usize;
    for n in [1usize,2,4,8,16,32]{
        let groups=f["groups"][n.to_string()].as_array().unwrap();
        assert_eq!(groups.len(),if n==1{8633}else{8});
        let (pairs,hints,input,_)=group(rows,&groups[0]);
        let (pairs2,hints2,input2,_)=group(rows,&groups[groups.len()-1]);
        let table=compile(&pairs,true);
        let ordinary=compile(&pairs,false);
        let table2=compile(&pairs2,true);
        let ordinary2=compile(&pairs2,false);
        assert_eq!(table.script.as_bytes(),table2.script.as_bytes());
        assert_eq!(ordinary.script.as_bytes(),ordinary2.script.as_bytes());
        assert_eq!(elements(&table.hint),hints);
        assert_eq!(elements(&table2.hint),hints2);
        assert_eq!(elements(&table.input),input);
        assert_eq!(elements(&table2.input),input2);
        assert!(ordinary.hint.is_empty()&&ordinary2.hint.is_empty());
        let mut tp=0usize;let mut op=0usize;
        let mut hint_min=usize::MAX;let mut hint_max=0usize;let mut hint_sum=0usize;
        for (i,g) in groups.iter().enumerate(){
            let (_,h,inp,want)=group(rows,g);
            assert_eq!(h.len(),9*n);
            // Each canonical numeric item is <=4 bytes, so one byte
            // of length prefix per hint. No vector count or tx framing.
            let hb=h.iter().map(|v|v.len()+1).sum::<usize>();
            hint_min=hint_min.min(hb);hint_max=hint_max.max(hb);hint_sum+=hb;
            let mut stack=h;stack.extend(inp.clone());
            let t=execute_script_with_witness(table.script.clone(),stack);
            assert!(t.error.is_none(),"table n={} case={} {:?}",n,i,t.error);
            assert!(t.remaining_script.is_empty());
            assert_eq!(t.final_stack.0.to_u8_array(),want,"table n={} case={}",n,i);
            let o=execute_script_with_witness(ordinary.script.clone(),inp);
            assert!(o.error.is_none(),"ordinary n={} case={} {:?}",n,i,o.error);
            assert!(o.remaining_script.is_empty());
            assert_eq!(o.final_stack.0.to_u8_array(),want,"ordinary n={} case={}",n,i);
            tp=tp.max(t.stats.max_nb_stack_items);op=op.max(o.stats.max_nb_stack_items);
        }
        products+=n*groups.len();
        results.push(json!({"batch_size":n,"batches":groups.len(),"products":n*groups.len(),
            "table_script_bytes":table.script.len(),"ordinary_script_bytes":ordinary.script.len(),
            "table_sha256":hex::encode(Sha256::digest(table.script.as_bytes())),
            "ordinary_sha256":hex::encode(Sha256::digest(ordinary.script.as_bytes())),
            "table_peak":tp,"ordinary_peak":op,"hint_items":9*n,
            "hint_serialized_bytes_min":hint_min,"hint_serialized_bytes_max":hint_max,
            "hint_serialized_bytes_mean":hint_sum as f64/groups.len() as f64,
            "matched":true}));
    }
    assert_eq!(products,9129);
    let receipt=json!({"schema":"spiral-klvm10-native-v1","products_per_path":products,
        "total_product_comparisons":2*products,"mismatches":0,
        "corpus_sha256":hex::encode(Sha256::digest(&raw)),"results":results,
        "native_executed":true,"bitcoin_core_executed":false,
        "scope":"canonical operands and honest arithmetic fixtures, shared table, locked direct Rust interpreter, assume-op-cat"});
    fs::write(env::var("SPIRAL_LIMB_RECEIPT").unwrap(),serde_json::to_string_pretty(&receipt).unwrap()+"\n").unwrap();
}

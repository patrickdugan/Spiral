//! Locked arithmetic differential test, independent of spending and proofs.
use bitcoin_scriptexec::execute_script_with_witness;
use rust_bitcoin_m31::{m31_sub,m31_neg};
use serde_json::{json,Value};
use sha2::{Digest,Sha256};
use std::{env,fs};

fn bytes(v:&Value)->Vec<Vec<u8>> {
    v.as_array().unwrap().iter().map(|x|hex::decode(x.as_str().unwrap()).unwrap()).collect()
}

#[test]
fn replay_sub_neg() {
    let raw=fs::read(env::var("SPIRAL_M31_EXT_CORPUS").unwrap()).unwrap();
    let fixture:Value=serde_json::from_slice(&raw).unwrap();
    assert_eq!(fixture["schema"],"spiral-klvm07-corpus-v1");
    let p=fixture["modulus"].as_u64().unwrap();
    assert_eq!(p,2147483647);
    let rows=fixture["rows"].as_array().unwrap();
    let mut results=Vec::new();
    for (name,script,expected_count) in [("sub",m31_sub(),8633usize),("neg",m31_neg(),8213usize)] {
        let mut count=0usize;
        let mut boundary=0usize;
        let mut peak=0usize;
        let mut lo=usize::MAX;
        let mut hi=0usize;
        let mut zero=0usize;
        for row in rows.iter().filter(|r|r["op"]==name) {
            let a=row["a"].as_u64().unwrap();
            assert!(a<p);
            let r=if name=="sub" {
                let b=row["b"].as_u64().unwrap();
                assert!(b<p);
                (a+p-b)%p
            } else {(p-a)%p};
            assert_eq!(row["expected"].as_u64().unwrap(),r);
            let info=execute_script_with_witness(script.clone(),bytes(&row["input"]));
            assert!(info.error.is_none(),"{} case {}: {:?}",name,count,info.error);
            assert!(info.remaining_script.is_empty());
            assert_eq!(info.final_stack.0.to_u8_array(),bytes(&row["output"]),"{} case {}",name,count);
            assert_eq!(info.stats.max_nb_stack_items,row["peak"].as_u64().unwrap() as usize);
            peak=peak.max(info.stats.max_nb_stack_items);
            lo=lo.min(info.stats.opcode_count);
            hi=hi.max(info.stats.opcode_count);
            if r==0 {zero+=1;}
            if row["class"]=="boundary" {boundary+=1;}
            count+=1;
        }
        assert_eq!(count,expected_count);
        let mut controls=Vec::new();
        for row in fixture["negative"].as_array().unwrap().iter().filter(|r|r["op"]==name) {
            let info=execute_script_with_witness(script.clone(),bytes(&row["input"]));
            assert!(info.error.is_some(),"expected decoding or underflow error: {}",row["label"]);
            controls.push(json!({"label":row["label"],"error":format!("{:?}",info.error.unwrap())}));
        }
        assert_eq!(controls.len(),if name=="sub" {6} else {5});
        results.push(json!({"op":name,"gadget_bytes":script.len(),
            "gadget_sha256":hex::encode(Sha256::digest(script.as_bytes())),
            "exact_stack_matches":count,"boundary_pairs_or_values":boundary,
            "seeded_pairs_or_values":count-boundary,"zero_results":zero,
            "peak_total_stack_items":peak,"opcode_count_min":lo,"opcode_count_max":hi,
            "negative_controls":controls,"mismatches":0}));
    }
    assert_eq!(rows.len(),16846);
    let receipt=json!({"schema":"spiral-klvm07-native-v1",
        "corpus_sha256":hex::encode(Sha256::digest(&raw)),
        "results":results,"total_exact_stack_matches":rows.len(),
        "native_gadget_executed":true,"bitcoin_core_executed":false,
        "scope":"isolated arithmetic; locked direct Rust interpreter, strict default numeric options"});
    fs::write(env::var("SPIRAL_M31_EXT_RECEIPT").unwrap(),serde_json::to_string_pretty(&receipt).unwrap()+"\n").unwrap();
}

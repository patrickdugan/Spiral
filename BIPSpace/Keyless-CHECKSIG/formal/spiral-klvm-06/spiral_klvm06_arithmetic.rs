//! Isolated differential arithmetic test. No spending, signing, or proof data.
//! The upstream execution helper internally supplies an empty synthetic context.
use bitcoin_scriptexec::execute_script_with_witness;
use rust_bitcoin_m31::m31_add;
use serde_json::{json, Value};
use sha2::{Digest, Sha256};
use std::{env, fs};

fn bytes(v: &Value) -> Vec<Vec<u8>> {
    v.as_array().expect("stack array").iter()
        .map(|x| hex::decode(x.as_str().expect("hex")).expect("stack bytes"))
        .collect()
}

#[test]
fn replay_klvm05_contract() {
    let raw = fs::read(env::var("SPIRAL_M31_CORPUS").expect("corpus path")).unwrap();
    let fixture: Value = serde_json::from_slice(&raw).unwrap();
    assert_eq!(fixture["schema"], "spiral-klvm06-corpus-v1");
    let p = fixture["modulus"].as_u64().unwrap();
    assert_eq!(p, 2147483647);
    let rows = fixture["rows"].as_array().unwrap();
    assert_eq!(rows.len(), 8633);
    let script = m31_add();
    let mut peak = 0usize;
    let mut op_min = usize::MAX;
    let mut op_max = 0usize;
    let mut boundary = 0usize;
    let mut seeded = 0usize;
    let mut zero = 0usize;
    for (i, row) in rows.iter().enumerate() {
        let a = row["a"].as_u64().unwrap();
        let b = row["b"].as_u64().unwrap();
        assert!(a < p && b < p);
        assert_eq!((a+b)%p, row["expected"].as_u64().unwrap());
        let input = bytes(&row["input"]);
        let expected = bytes(&row["output"]);
        // Do not conflate completion of an arithmetic fragment with
        // Tapscript final-stack truth/cleanstack acceptance.
        let info = execute_script_with_witness(script.clone(), input);
        assert!(info.error.is_none(), "arithmetic case {}: {:?}", i, info.error);
        assert!(info.remaining_script.is_empty(), "incomplete case {}", i);
        assert_eq!(info.final_stack.0.to_u8_array(), expected, "stack case {}", i);
        assert_eq!(info.stats.max_nb_stack_items,
                   row["peak"].as_u64().unwrap() as usize, "peak case {}", i);
        peak = peak.max(info.stats.max_nb_stack_items);
        op_min = op_min.min(info.stats.opcode_count);
        op_max = op_max.max(info.stats.opcode_count);
        if (a+b)%p == 0 { zero += 1; }
        match row["class"].as_str().unwrap() {
            "boundary" => boundary += 1,
            "seeded" => seeded += 1,
            _ => panic!("unexpected case class"),
        }
    }
    assert_eq!((boundary, seeded), (441,8192));
    let mut aborts = Vec::new();
    for row in fixture["negative"].as_array().unwrap() {
        let info = execute_script_with_witness(script.clone(), bytes(&row["input"]));
        assert!(info.error.is_some(), "expected numeric/stack error: {}", row["label"]);
        aborts.push(json!({"label":row["label"],"error":format!("{:?}",info.error.unwrap())}));
    }
    assert_eq!(aborts.len(), 6);
    let receipt = json!({
        "schema":"spiral-klvm06-native-v1",
        "corpus_sha256":hex::encode(Sha256::digest(&raw)),
        "gadget_sha256":hex::encode(Sha256::digest(script.as_bytes())),
        "gadget_bytes":script.len(),
        "boundary_pairs":boundary,"seeded_pairs":seeded,
        "zero_residue_pairs":zero,"exact_stack_matches":rows.len(),
        "peak_total_stack_items":peak,
        "interpreter_opcode_count_min":op_min,"interpreter_opcode_count_max":op_max,
        "negative_cases":aborts,"mismatches":0,
        "native_gadget_executed":true,
        "bitcoin_core_executed":false,
        "scope":"locked Circle direct Rust interpreter; default strict numeric decoding; isolated arithmetic"
    });
    fs::write(env::var("SPIRAL_M31_RECEIPT").unwrap(),
              serde_json::to_string_pretty(&receipt).unwrap()+"\n").unwrap();
}

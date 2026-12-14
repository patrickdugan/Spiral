//! Fixed published positive signature and RFC group conformance benchmark.
//! No user-supplied inputs, private keys, signing, wallet or transaction integration.
use crrl::decaf448::{Point, Scalar};
use secp256k1::{schnorr::Signature, Secp256k1, VerifyOnly, XOnlyPublicKey};
use sha2::{Digest, Sha256};
use std::hint::black_box;
use std::time::Instant;

const FIXTURES: &str = include_str!("../public-fixtures.txt");

fn hex(s: &str) -> Vec<u8> {
    assert_eq!(s.len() % 2, 0);
    s.as_bytes().chunks_exact(2).map(|b| {
        u8::from_str_radix(std::str::from_utf8(b).unwrap(), 16).unwrap()
    }).collect()
}
type Fixture = (Vec<u8>, Vec<u8>, Vec<u8>);

fn k1(ctx: &Secp256k1<VerifyOnly>, f: &Fixture) {
    let pk = XOnlyPublicKey::from_byte_array(f.0.as_slice().try_into().unwrap()).unwrap();
    let sig = Signature::from_byte_array(f.2.as_slice().try_into().unwrap());
    assert!(ctx.verify_schnorr(&sig, &f.1, &pk).is_ok());
}

// Algorithm V on the fixed positive public tuples, using independent group APIs.
fn decaf(f: &Fixture, joint: bool) {
    let (pk, m, sig) = (&f.0, &f.1, &f.2);
    assert_eq!((pk.len(), m.len(), sig.len()), (56, 32, 112));
    let p = Point::decode(pk).unwrap();
    let r = Point::decode(&sig[..56]).unwrap();
    assert_eq!(p.isneutral(), 0);
    assert_eq!(r.isneutral(), 0);
    let s = Scalar::decode(&sig[56..]).unwrap();
    let tag = Sha256::digest(b"decaf448/schnorr/challenge");
    let mut wide = [0u8;128];
    for i in 0..4 {
        let mut h = Sha256::new();
        h.update(&tag);
        h.update(&tag);
        h.update(&sig[..56]);
        h.update(pk);
        h.update(m);
        h.update([i as u8]);
        wide[32*i..32*(i+1)].copy_from_slice(&h.finalize());
    }
    let e = Scalar::decode_reduce(&wide[..112]);
    if joint {
        // Public group equation checked using the library's joint multiplication
        // and its Decaf quotient equality, on published positive fixtures only.
        assert_ne!(p.mul_add_mulgen_vartime(&(-e), &s).equals(r), 0);
    } else {
        assert_ne!(Point::mulgen(&s).equals(r + p * e), 0);
    }
}

fn main() {
    assert_eq!(std::env::args().count(), 1, "fixed fixtures only");
    let (mut g, mut invalid, mut derivation) = (0usize,0usize,0usize);
    let (mut fs, mut fk) = (Vec::<Fixture>::new(),Vec::<Fixture>::new());
    for line in FIXTURES.lines() {
        let row: Vec<&str> = line.split_whitespace().collect();
        match row[0] {
            "G" => {
                let bytes=hex(row[1]);
                assert_eq!(bytes.len(),56);
                let p=Point::decode(&bytes).unwrap();
                assert_eq!(p.encode().as_slice(),bytes.as_slice());
                let n=Scalar::decode_reduce(&[g as u8]);
                assert_eq!(Point::mulgen(&n).encode().as_slice(),bytes.as_slice());
                g+=1;
            },
            "I" => {
                assert!(Point::decode(&hex(row[1])).is_none());
                invalid+=1;
            },
            "D" => {
                let input=hex(row[1]); let output=hex(row[2]);
                assert_eq!(input.len(),112);
                assert_eq!(Point::one_way_map(&input).encode().as_slice(),output.as_slice());
                derivation+=1;
            },
            "S" => fs.push((hex(row[1]),hex(row[2]),hex(row[3]))),
            "K" => fk.push((hex(row[1]),hex(row[2]),hex(row[3]))),
            _ => panic!("unexpected fixture class"),
        }
    }
    assert_eq!((g,invalid,derivation,fs.len(),fk.len()),(16,21,7,2,2));
    let ctx=Secp256k1::verification_only();
    let call=|i:usize,j:usize| match j {
        0 => k1(&ctx,black_box(&fk[i])),
        1 => decaf(black_box(&fs[i]),false),
        2 => decaf(black_box(&fs[i]),true),
        _ => unreachable!(),
    };
    for i in 0..2 {for j in 0..3 {for _ in 0..8 {call(i,j)}}}
    let mut samples: Vec<Vec<Vec<u64>>> = vec![vec![Vec::new();3];2];
    for n in 0..101 {
        for a in 0..2 {
            let i=(a+n)%2;
            for b in 0..3 {
                let j=(b+n)%3;
                let t=Instant::now();
                call(i,j);
                samples[i][j].push(t.elapsed().as_nanos() as u64);
            }
        }
    }
    assert!(samples.iter().flatten().all(|s|s.len()==101&&s.iter().all(|&n|n>0)));
    println!("{{\"generator_vectors\":{},\"invalid_vectors\":{},\"derivation_vectors\":{},\"schnorr448_vectors\":{},\"bip340_vectors\":{},\"methods\":[\"libsecp256k1_bip340\",\"crrl_decaf448_separate\",\"crrl_decaf448_joint\"],\"samples_ns\":{:?}}}",
        g,invalid,derivation,fs.len(),fk.len(),samples);
}

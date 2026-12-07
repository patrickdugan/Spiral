"""Prepare the exact KLVM-05 arithmetic corpus, and check locked build provenance.

No real transactions, signatures, proof material, or node calls.
"""
import argparse
import hashlib
import itertools
import json
import random
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"spiral-klvm-05"))
from arithmetic_audit import P, encode_num, replay

CIRCLE="9540164f243b23e4ca995c153f70ec64744df28a"
LOCK_BLOB="b179f9b80f057731284a0b7284754cc7ba00dd89"
DIRECT={
    "rust-bitcoin-m31":"551735b3efa7dc79698cb55d9b17149a39b7768e",
    "bitcoin-scriptexec":"fac1401b68baa2e3cb48b126ec1a691d28707567",
    "bitcoin-script":"2f2510ab9e616eaae5b0db807d13c40eae6964a0",
    "bitcoin-script-dsl":"e6f986abd27aebfe76617e4017eb3a390a7fc984",
    "stwo-prover":"d4c18cb8c5ea823312b097bc620e99e4da8f864b",
}
EDGE=(0,1,2,126,127,128,129,254,255,256,32767,32768,65535,65536,
      8388607,8388608,P//2,P//2+1,P-3,P-2,P-1)

def require(ok,msg):
    if not ok:
        raise ValueError(msg)

def row(a,b,tail,kind):
    r,_,peak=replay(a,b,tail)
    return {"a":a,"b":b,"expected":r,"class":kind,
            "input":[x.hex() for x in (*tail,encode_num(a),encode_num(b))],
            "output":[x.hex() for x in (*tail,encode_num(r))],
            "peak":len(tail)+peak}

def corpus():
    rows=[row(a,b,(b"sentinel",b"\x00"),"boundary")
          for a,b in itertools.product(EDGE,repeat=2)]
    rng=random.Random(51005)
    rows.extend(row(rng.randrange(P),rng.randrange(P),(b"untouched",),"seeded")
                for _ in range(8192))
    # These are isolated numeric-decoder/stack errors, not a claim that
    # the field gadget rejects every noncanonical field representative.
    negative=[
        {"label":"empty","input":[]},
        {"label":"singleton","input":["01"]},
        {"label":"nonminimal_zero","input":["01","00"]},
        {"label":"negative_zero","input":["01","80"]},
        {"label":"nonminimal_one","input":["01","0100"]},
        {"label":"overwidth_operand","input":["01","0000000001"]},
    ]
    return {"schema":"spiral-klvm06-corpus-v1","modulus":P,"rows":rows,
            "negative":negative,"expected_rows":8633,
            "scope":"isolated field addition; strict reference encodings"}

def canonical_json(value):
    return (json.dumps(value,sort_keys=True,separators=(",",":"))+"\n").encode()

def check_metadata(meta,lock):
    blob=hashlib.sha1(b"blob "+str(len(lock)).encode()+b"\0"+lock).hexdigest()
    require(blob==LOCK_BLOB,"Circle Cargo.lock differs")
    packages={p["id"]:p for p in meta["packages"]}
    nodes={n["id"]:n for n in meta["resolve"]["nodes"]}
    root=meta["resolve"]["root"]
    require(packages[root]["name"]=="bitcoin-circle-stark","unexpected root")
    direct=[packages[d["pkg"]] for d in nodes[root]["deps"]]
    resolved={}
    for name,rev in DIRECT.items():
        found=[p for p in direct if p["name"]==name]
        require(len(found)==1,"ambiguous direct package: "+name)
        p=found[0]
        require((p.get("source") or "").endswith("#"+rev),"revision: "+name)
        resolved[name]={"id":p["id"],"source":p["source"],"version":p["version"]}
    bitcoin=[p for p in direct if p["name"]=="bitcoin"]
    require(len(bitcoin)==1 and bitcoin[0]["version"]=="0.32.5","bitcoin version")
    require((bitcoin[0].get("source") or "").startswith("registry+"),"bitcoin source")
    resolved["bitcoin"]={"id":bitcoin[0]["id"],"source":bitcoin[0]["source"],
                         "version":bitcoin[0]["version"]}
    return {"schema":"spiral-klvm06-build-v1","circle_revision":CIRCLE,
            "lock_git_blob":blob,"lock_sha256":hashlib.sha256(lock).hexdigest(),
            "direct":resolved,"locked":True}

def main():
    p=argparse.ArgumentParser()
    sub=p.add_subparsers(dest="cmd",required=True)
    a=sub.add_parser("corpus");a.add_argument("path",type=Path)
    a=sub.add_parser("provenance")
    a.add_argument("metadata",type=Path);a.add_argument("lock",type=Path)
    a.add_argument("output",type=Path)
    args=p.parse_args()
    if args.cmd=="corpus":
        args.path.write_bytes(canonical_json(corpus()))
        print(hashlib.sha256(args.path.read_bytes()).hexdigest(),args.path)
    else:
        args.output.write_bytes(canonical_json(check_metadata(
            json.loads(args.metadata.read_text()),args.lock.read_bytes())))
        print(args.output.read_text())

if __name__=="__main__":
    main()

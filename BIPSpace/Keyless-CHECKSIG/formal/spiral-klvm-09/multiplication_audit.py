"""Source-shaped radix-4 multiplication audit; no transaction or proof data."""
import itertools
import json
import random
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/"spiral-klvm-06"),str(HERE.parent/"spiral-klvm-05")]
from native_corpus import corpus as scalar_corpus, canonical_json, EDGE, P
from arithmetic_audit import encode_num,load_sources,require

def source_check():
    d=json.loads((HERE.parent/"spiral-klvm-05"/"source-ledger.json").read_text())
    s=load_sources(d)
    for anchor in ("pub fn m31_to_bits()", "for i in 0..30",
                   "fn m31_mul_common()", "for _ in 0..14",
                   "pub fn m31_mul()", "for _ in 0..31",
                   "m31_mul_common"):
        require(anchor in s["gadget"],"source anchor: "+anchor)
    require("cs.insert_script(rust_bitcoin_m31::m31_mul, [self.variable, rhs.variable])" in s["wrapper"],
            "ordinary M31 DSL multiplication wrapper")
    return {"source_pins":len(s),"multiplier_anchors":8}

def add(a,b):
    require(0<=a<P and 0<=b<P,"canonical add")
    v=a+(b-P)
    require(-P<=v<P,"bounded signed addition")
    return v+P if v<0 else v

def twisted_add(a,b):
    require(-P<=a<0 and -P<=b<0,"twisted domain")
    v=a+(b+P)
    require(-P<=v<P,"bounded twisted addition")
    return v-P if v>=0 else v

def digits_of(b):
    require(type(b) is int and 0<=b<P,"canonical multiplier")
    bits=[(b>>i)&1 for i in range(30,-1,-1)]
    digits=[bits[0]]+[2*bits[i]+bits[i+1] for i in range(1,31,2)]
    x=0
    for d in digits:
        x=4*x+d
    require(x==b,"radix decomposition")
    return bits,digits

def replay(a,b):
    require(type(a) is int and 0<=a<P,"canonical multiplicand")
    bits,digits=digits_of(b)
    t=a-P
    t2=twisted_add(t,t)
    t3=twisted_add(t2,t)
    table=(-P,t,t2,t3)
    require([x+P for x in table]==[(a*d)%P for d in range(4)],"table semantics")
    r=0
    prefix=0
    for d in digits:
        r=add(r,r)
        r=add(r,r)
        v=r+table[d]
        require(-P<=v<P,"bounded digit addition")
        r=v+P if v<0 else v
        prefix=4*prefix+d
        require(0<=r<P and r==(a*prefix)%P,"Horner invariant")
    require(r==(a*b)%P,"product")
    return r,bits,digits

def corpus():
    rows=[]
    scalars=scalar_corpus()
    for s in scalars["rows"]:
        a,b=s["a"],s["b"]
        r,_,_=replay(a,b)
        rows.append({"a":a,"b":b,"class":s["class"],
                     "input":[encode_num(a).hex(),encode_num(b).hex()],
                     "output":[encode_num(r).hex()],"expected":r})
    values=list(EDGE)+[s["b"] for s in scalars["rows"] if s["class"]=="seeded"]
    bits=[]
    for b in values:
        enc,digits=digits_of(b)
        bits.append({"b":b,"input":[encode_num(b).hex()],
                     "output":[encode_num(x).hex() for x in enc],
                     "digits":digits})
    return {"schema":"spiral-klvm09-corpus-v1","modulus":P,"products":rows,"bits":bits}

def report(c):
    return {"product_pairs":len(c["products"]),"bit_decompositions":len(c["bits"]),
            "radix_digit_steps":16*len(c["products"]),
            "boundary_products":sum(r["class"]=="boundary" for r in c["products"]),
            "seeded_products":sum(r["class"]=="seeded" for r in c["products"]),
            "source":source_check(),"mismatches":0,"native_executed":False}

if __name__=="__main__":
    c=corpus()
    print(json.dumps(report(c),indent=2))
    if len(sys.argv)==2:
        Path(sys.argv[1]).write_bytes(canonical_json(c))

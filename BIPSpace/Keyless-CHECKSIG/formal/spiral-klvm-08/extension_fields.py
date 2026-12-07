"""Deterministic coordinate corpus and static provenance checks."""
import itertools
import json
import random
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/"spiral-klvm-06"),str(HERE.parent/"spiral-klvm-05")]
from native_corpus import canonical_json,P
from arithmetic_audit import encode_num,load_sources,require

BOUNDARY=(0,1,P-1)
WIDTH={"cm31":2,"qm31":4}
OPS=("add","sub","neg")

def row(kind,op,a,b,category):
    if op=="add":
        result=[(x+y)%P for x,y in zip(a,b)]
    elif op=="sub":
        result=[(x-y)%P for x,y in zip(a,b)]
    else:
        result=[(-x)%P for x in a]
    # Logical order is real then imaginary, first half then second.
    # The pinned BVar lists reverse this order.
    input_coords=list(reversed(a))+([] if b is None else list(reversed(b)))
    output_coords=list(reversed(result))
    return {"kind":kind,"op":op,"a":list(a),"b":None if b is None else list(b),
            "class":category,"expected":result,
            "input":[encode_num(x).hex() for x in input_coords],
            "output":[encode_num(x).hex() for x in output_coords]}

def corpus():
    rows=[]
    rng=random.Random(81008)
    for kind,width in WIDTH.items():
        for op in OPS:
            arity=width if op=="neg" else 2*width
            for values in itertools.product(BOUNDARY,repeat=arity):
                rows.append(row(kind,op,values[:width],
                    None if op=="neg" else values[width:],"boundary"))
            for _ in range(1024):
                a=tuple(rng.randrange(P) for _ in range(width))
                b=None if op=="neg" else tuple(rng.randrange(P) for _ in range(width))
                rows.append(row(kind,op,a,b,"seeded"))
    return {"schema":"spiral-klvm08-corpus-v1","modulus":P,"rows":rows}

def report(c):
    counts={}
    for kind in WIDTH:
        for op in OPS:
            rs=[r for r in c["rows"] if r["kind"]==kind and r["op"]==op]
            counts[kind+"_"+op]={"cases":len(rs),"boundary":sum(r["class"]=="boundary" for r in rs),"seeded":1024}
    return counts

def source_check():
    d=json.loads((HERE/"source-ledger.json").read_text())
    src=load_sources(d)
    require(d["production"]=="disabled","production gate")
    return {"source_pins":len(src),"anchors":sum(len(s["anchors"]) for s in d["source_pins"])}

if __name__=="__main__":
    c=corpus()
    print(json.dumps({"source":source_check(),"cases":report(c),"total":len(c["rows"]),"native_executed":False},indent=2))
    if len(sys.argv)==2:
        Path(sys.argv[1]).write_bytes(canonical_json(c))

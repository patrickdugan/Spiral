"""Finite arithmetic audit on canonical field operands only."""
import json
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/"spiral-klvm-06"),str(HERE.parent/"spiral-klvm-05")]
from native_corpus import corpus as scalar_corpus,canonical_json,P
from arithmetic_audit import encode_num,load_sources,require

TABLE=tuple(i*i//4 for i in range(513))
SIZES=(1,2,4,8,16,32)

def lookup_audit():
    count=0
    for a in range(256):
        for b in range(256):
            require(TABLE[a+b]-TABLE[abs(a-b)]==a*b,"lookup identity")
            count+=1
    return count

def limbs(a):
    require(type(a) is int and 0<=a<P,"canonical input")
    out=[(a>>(8*i))&255 for i in range(4)]
    require(out[3]<128 and sum(v*256**i for i,v in enumerate(out))==a,"limbs")
    return out

def row(a,b):
    al,bl=limbs(a),limbs(b)
    c=[0]*7
    for i,x in enumerate(al):
        for j,y in enumerate(bl):
            c[i+j]+=TABLE[x+y]-TABLE[abs(x-y)]
    require(sum(x*256**i for i,x in enumerate(c))==a*b,"convolution")
    f=[c[0]+2*c[4],c[1]+2*c[5],c[2]+2*c[6],c[3]]
    packed=sum(x*256**i for i,x in enumerate(f))
    q=packed//P
    t=f[3]-128*q
    numeric=[q,128*q,t]
    for v in reversed(f[:3]):
        numeric.extend([t*256,t*256+v])
        t=t*256+v
    r=t+q
    numeric.append(r)
    require(all(-P<=x<=P for x in numeric),"canonical-case intermediate range")
    require(0<=r<P and r==a*b%P,"reduction")
    return {"a":a,"b":b,"expected":r,"folded":f,
            "hints":[encode_num(x).hex() for x in al+bl+[q]],
            "input":[encode_num(a).hex(),encode_num(b).hex()],
            "output":[encode_num(r).hex()],
            "numeric_min":min(numeric),"numeric_max":max(numeric)}

def corpus():
    rows=[row(r["a"],r["b"]) for r in scalar_corpus()["rows"]]
    groups={str(n):[[i] for i in range(len(rows))] if n==1 else
            [list(range(441+j*n,441+(j+1)*n)) for j in range(8)] for n in SIZES}
    return {"schema":"spiral-klvm10-corpus-v1","modulus":P,"rows":rows,"groups":groups}

def report(c):
    d=json.loads((HERE/"source-ledger.json").read_text())
    sources=load_sources(d)
    require(d["production"]=="disabled","production gate")
    return {"source_pins":len(sources),"lookup_pairs":lookup_audit(),
            "canonical_pairs":len(c["rows"]),
            "batch_cases":sum(len(g) for g in c["groups"].values()),
            "products_per_native_path":sum(int(n)*len(g) for n,g in c["groups"].items()),
            "numeric_min":min(r["numeric_min"] for r in c["rows"]),
            "numeric_max":max(r["numeric_max"] for r in c["rows"]),
            "native_executed":False}

if __name__=="__main__":
    c=corpus()
    print(json.dumps(report(c),indent=2))
    if len(sys.argv)==2:
        Path(sys.argv[1]).write_bytes(canonical_json(c))

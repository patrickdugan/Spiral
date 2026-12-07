"""Finite, source-shaped arithmetic audit and locked-interpreter corpus.
Only ordinary field arithmetic and opaque stack data are involved.
"""
import json
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/"spiral-klvm-06"),str(HERE.parent/"spiral-klvm-05")]
from native_corpus import corpus as addition_corpus, canonical_json, EDGE, P
from arithmetic_audit import encode_num, decode_num, load_sources, source_body, require


def source_check():
    d=json.loads((HERE.parent/"spiral-klvm-05"/"source-ledger.json").read_text())
    src=load_sources(d)
    expected={
        "m31_sub":"OP_SUB m31_adjust",
        "m31_adjust":"OP_DUP 0 OP_LESSTHAN OP_IF { MOD } OP_ADD OP_ENDIF",
        "m31_neg":"{ MOD } OP_SWAP OP_SUB OP_DUP { MOD } OP_EQUAL OP_IF OP_DROP 0 OP_ENDIF",
    }
    for name,body in expected.items():
        require(source_body(src["gadget"],name)==body,"source body: "+name)
    require("cs.insert_script(rust_bitcoin_m31::m31_sub, [self.variable, rhs.variable])" in src["wrapper"],"sub wrapper")
    require("cs.insert_script(rust_bitcoin_m31::m31_neg, [self.variable])" in src["wrapper"],"neg wrapper")
    return {"source_pins":len(src),"source_bodies":len(expected),"wrappers":2}


def replay(op,a,b=None,tail=()):
    require(type(a) is int and 0<=a<P,"canonical a")
    require(op in ("sub","neg"),"arithmetic operation")
    if op=="sub":
        require(type(b) is int and 0<=b<P,"canonical b")
    st=list(tail)+[encode_num(a)]
    if op=="sub":
        st.append(encode_num(b))
    initial=tuple(st)
    peak=len(st)
    intermediates=[]
    def push(v):
        nonlocal peak
        raw=encode_num(v)
        require(len(raw)<=4,"numeric intermediate width")
        intermediates.append(v)
        st.append(raw)
        peak=max(peak,len(st))
    def binary(f):
        y=decode_num(st.pop())
        x=decode_num(st.pop())
        push(f(x,y))
    def dup():
        nonlocal peak
        st.append(st[-1])
        peak=max(peak,len(st))
    if op=="sub":
        binary(lambda x,y:x-y)
        dup()
        push(0)
        binary(lambda x,y:int(x<y))
        flag=decode_num(st.pop())
        if flag:
            push(P)
            binary(lambda x,y:x+y)
        expected=(a-b)%P
    else:
        push(P)
        st[-1],st[-2]=st[-2],st[-1]
        binary(lambda x,y:x-y)
        dup()
        push(P)
        # Byte equality of canonical numeric encodings, as in source.
        y=st.pop()
        x=st.pop()
        push(int(x==y))
        flag=decode_num(st.pop())
        if flag:
            st.pop()
            push(0)
        expected=(-a)%P
    require(flag in (0,1),"conditional bit")
    require(tuple(st[:-1])==tuple(tail),"preserved suffix")
    require(decode_num(st[-1])==expected and 0<=expected<P,"arithmetic result")
    require(all(-P<=v<=P for v in intermediates),"numeric range")
    return {"op":op,"a":a,"b":b,"expected":expected,"input":[x.hex() for x in initial],
            "output":[x.hex() for x in st],"peak":peak,"adjusted":bool(flag)}


def corpus():
    add=addition_corpus()
    sub=[]
    neg=[]
    for r in add["rows"]:
        tail=tuple(bytes.fromhex(x) for x in r["input"][:-2])
        s=replay("sub",r["a"],r["b"],tail)
        s["class"]=r["class"]
        sub.append(s)
        # One negation per seeded addition pair, retaining the same seed.
        if r["class"]=="seeded":
            n=replay("neg",r["a"],tail=tail)
            n["class"]="seeded"
            neg.append(n)
    for a in EDGE:
        n=replay("neg",a,tail=(b"sentinel",b"\x00"))
        n["class"]="boundary"
        neg.append(n)
    negative=[dict(x,op="sub") for x in add["negative"]]
    negative.extend({"op":"neg","label":label,"input":inp} for label,inp in [
        ("empty",[]),("nonminimal_zero",["00"]),("negative_zero",["80"]),
        ("nonminimal_one",["0100"]),("overwidth_operand",["0000000001"])])
    return {"schema":"spiral-klvm07-corpus-v1","modulus":P,
            "rows":sub+neg,"negative":negative}


def report(c):
    out={}
    for op in ("sub","neg"):
        rs=[r for r in c["rows"] if r["op"]==op]
        out[op]={"cases":len(rs),"boundary":sum(r["class"]=="boundary" for r in rs),
                 "seeded":sum(r["class"]=="seeded" for r in rs),
                 "adjusted":sum(r["adjusted"] for r in rs),
                 "zero_results":sum(r["expected"]==0 for r in rs),
                 "peak_combined_model":max(r["peak"] for r in rs)}
    return out


if __name__=="__main__":
    c=corpus()
    print(json.dumps({"source":source_check(),"model":report(c),
                      "negative_controls_registered":len(c["negative"]),
                      "native_gadget_executed":False},indent=2))
    if len(sys.argv)==2:
        Path(sys.argv[1]).write_bytes(canonical_json(c))

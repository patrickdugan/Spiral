"""Defensive audit of a single arithmetic primitive, with no Script bytecode
generation, node calls, proof generation, keys or transaction handling."""
import hashlib
import json
import random
import re
from itertools import product
from pathlib import Path
from urllib.parse import quote
from urllib.request import urlopen

HERE=Path(__file__).resolve().parent
P=2147483647


def require(ok,label):
    if not ok:
        raise ValueError(label)


def load_sources(ledger):
    out={}
    for s in ledger["source_pins"]:
        url="https://raw.githubusercontent.com/"+s["repo"]+"/"+s["ref"]+"/"+quote(s["path"],safe="/")
        with urlopen(url,timeout=30) as r:
            data=r.read()
        require(hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()==s["blob"],
                "source identity: "+s["id"])
        src=data.decode("utf-8")
        require(all(a in src for a in s["anchors"]),"source anchor: "+s["id"])
        out[s["id"]]=src
    return out


def source_body(src,name):
    m=re.search(r"(?:pub )?fn "+name+r"\(\) -> Script\s*\{\s*script!\s*\{(.*?)\n\s*\}\s*\n\}",src,re.S)
    require(m is not None,"unrecognized primitive: "+name)
    return " ".join(m[1].split())


def source_contract(src):
    expected={
        "m31_add":"m31_to_n31 m31_add_n31",
        "m31_to_n31":"{ MOD } OP_SUB",
        "m31_add_n31":"OP_ADD m31_adjust",
        "m31_adjust":"OP_DUP 0 OP_LESSTHAN OP_IF { MOD } OP_ADD OP_ENDIF",
    }
    for k,v in expected.items():
        require(source_body(src,k)==v,"source body differs: "+k)
    return len(expected)


def encode_num(x):
    """Reference minimal signed-magnitude little-endian numeric encoding."""
    require(type(x) is int,"integer required")
    if x==0:
        return b""
    out=bytearray()
    a=abs(x)
    while a:
        out.append(a&255)
        a>>=8
    if out[-1]&128:
        out.append(128 if x<0 else 0)
    elif x<0:
        out[-1]|=128
    return bytes(out)


def decode_num(raw,strict=True):
    require(type(raw) is bytes and len(raw)<=4,"numeric width")
    if not raw:
        return 0
    magnitude=int.from_bytes(raw,"little") & ((1<<(8*len(raw)-1))-1)
    x=-magnitude if raw[-1]&128 else magnitude
    if strict:
        require(encode_num(x)==raw,"nonminimal numeric encoding")
    return x


def replay(a,b,tail=()):
    """Source-shaped arithmetic operations on a strict numeric reference stack.

    Top is the right end. This is not the Core interpreter. The caller's
    canonical-field contract is explicitly checked outside the gadget.
    """
    require(0<=a<P and 0<=b<P,"field domain")
    st=list(tail)+[encode_num(a),encode_num(b)]
    values=[]
    high=len(st)
    def push(x):
        nonlocal high
        raw=encode_num(x)
        require(len(raw)<=4,"intermediate width")
        st.append(raw)
        values.append(x)
        high=max(high,len(st))
    def binary(fn):
        require(len(st)>=2,"underflow")
        r=decode_num(st.pop())
        l=decode_num(st.pop())
        push(fn(l,r))
    push(P)
    binary(lambda x,y:x-y)
    binary(lambda x,y:x+y)
    st.append(st[-1])
    high=max(high,len(st))
    push(0)
    binary(lambda x,y:int(x<y))
    flag=decode_num(st.pop())
    require(flag in (0,1),"conditional encoding")
    if flag:
        push(P)
        binary(lambda x,y:x+y)
    require(st[:-1]==list(tail),"suffix changed")
    answer=decode_num(st[-1])
    require(answer==(a+b)%P and 0<=answer<P,"modular addition")
    return answer,values,high-len(tail)


def finite_audit():
    edge=(0,1,2,126,127,128,129,254,255,256,32767,32768,
          65535,65536,8388607,8388608,P//2,P//2+1,P-3,P-2,P-1)
    pairs=0
    low=P
    high=-P
    stack_peak=0
    negative=nonnegative=0
    for a,b in product(edge,repeat=2):
        answer,values,peak=replay(a,b,(b"sentinel",b"\x00"))
        low=min(low,*values); high=max(high,*values); stack_peak=max(stack_peak,peak)
        negative+=a+b<P
        nonnegative+=a+b>=P
        pairs+=1
    rng=random.Random(51005)
    for _ in range(8192):
        a,b=rng.randrange(P),rng.randrange(P)
        answer,values,peak=replay(a,b,(b"untouched",))
        low=min(low,*values); high=max(high,*values); stack_peak=max(stack_peak,peak)
        negative+=a+b<P
        nonnegative+=a+b>=P
        pairs+=1
    # Exact encoding round-trips at every byte-width transition.
    nums={0,P,-P}
    for i in (7,15,23,31):
        for j in (-2,-1,0,1,2):
            x=(1<<i)+j
            if 0<=x<=P:
                nums.update((x,-x))
    for n in nums:
        require(decode_num(encode_num(n))==n,"numeric roundtrip")
    require(low>=-P and high<=P,"observed numeric range")
    require(stack_peak==3,"unexpected model peak")
    return {"edge_pairs":len(edge)**2,"seeded_pairs":8192,"pairs":pairs,
            "negative_adjust_cases":negative,"nonnegative_adjust_cases":nonnegative,
            "strict_numeric_roundtrips":len(nums),"minimum_numeric_intermediate":low,
            "maximum_numeric_intermediate":high,"peak_local_stack_items":stack_peak,
            "mismatches":0}


def audit(ledger,sources):
    require(set(sources)=={x["id"] for x in ledger["source_pins"]},"source inventory")
    matched=source_contract(sources["gadget"])
    require(ledger["contracts"]["production"]=="disabled","production gate")
    return {"schema":"spiral-klvm05-receipt-v1","source_pins_checked":len(sources),
            "source_bodies_matched":matched,"finite":finite_audit(),
            "source_anchors_checked":sum(len(s["anchors"]) for s in ledger["source_pins"]),
            "contracts":ledger["contracts"],"native_gadget_executed":False,
            "core_runtime_correspondence_proved":False,"actual_compiler_refinement_proved":False}


if __name__=="__main__":
    d=json.loads((HERE/"source-ledger.json").read_text())
    print(json.dumps(audit(d,load_sources(d)),indent=2))

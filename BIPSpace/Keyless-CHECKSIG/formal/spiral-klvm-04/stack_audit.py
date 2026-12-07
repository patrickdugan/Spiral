"""Source-shaped label-stack audit.

The only objects moved are integer allocation labels. No Script bytes,
crypto operations, transaction data, real witnesses or network actions.
"""
from itertools import combinations, product
from pathlib import Path
from urllib.request import urlopen
from urllib.parse import quote
import hashlib
import json

HERE=Path(__file__).resolve().parent


def require(ok,message):
    if not ok:
        raise ValueError(message)


def load_sources(d):
    out={}
    for s in d["source_pins"]:
        url="https://raw.githubusercontent.com/"+s["repo"]+"/"+s["ref"]+"/"+quote(s["path"],safe="/")
        with urlopen(url,timeout=30) as f:
            raw=f.read()
        sha=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
        require(sha==s["blob"],"source identity "+s["id"])
        src=raw.decode()
        require(all(a in src for a in s["anchors"]),"source anchor "+s["id"])
        out[s["id"]]=src
    return out


def subsets(xs):
    for n in range(len(xs)+1):
        yield from combinations(xs,n)


def operand_plan(base,args,required):
    # Actual source-shaped rank count, independent from physical indexing.
    # base is unique ascending allocation IDs; physical stack is top-first.
    require(tuple(sorted(set(base)))==base,"ordered unique live slots")
    require(set(args)<=set(base) and set(required)<=set(base),"missing live slot")
    live=set(base)
    pending=[-2,-1]
    st=list(reversed(base))+pending
    picks=rolls=0
    for i,x in enumerate(args):
        require(x in live,"selected slot not live")
        pos=sum(j>=x for j in live)-1
        distance=pos+i
        require(st[distance]==x,"wrong physical operand")
        can_roll=x not in args[i+1:] and x not in required
        if can_roll:
            v=st.pop(distance)
            live.remove(x)
            rolls+=1
        else:
            v=st[distance]
            picks+=1
        st.insert(0,v)
        expected=list(reversed(args[:i+1]))+sorted(live,reverse=True)+pending
        require(st==expected,"prefix/persistent suffix invariant")
    # Independent semantic reference: retire precisely the used IDs not
    # required by a later primitive or by the output list.
    expected_live=set(base)-(set(args)-set(required))
    require(live==expected_live,"last-use rule")
    require(set(required)<=live,"required ID lost")
    require(st==list(reversed(args))+sorted(expected_live,reverse=True)+pending,
            "operand order")
    return {"picks":picks,"rolls":rolls,"live":tuple(sorted(live))}


def output_plan(base,outputs):
    require(set(outputs)<=set(base),"output missing")
    live=set(base)
    st=list(reversed(base))
    protected=[-3,-4]
    alt=protected.copy()
    rev=outputs[::-1]
    for i,x in enumerate(rev):
        rank=sum(j>=x for j in live)-1
        require(st[rank]==x,"output rank")
        # Exact pinned source condition includes the current element.
        # It is therefore always true; output collection uses copies.
        require(x in rev[i:],"inclusive suffix must contain its current element")
        alt.insert(0,st[rank])
    require(alt==list(outputs)+protected,"reverse collection")
    st=[]
    for _ in outputs:
        st.insert(0,alt.pop(0))
    require(st==list(reversed(outputs)),"restored output order")
    require(alt==protected,"protected abstract prefix changed")
    return st


def finite_audit():
    operand_cases=output_cases=picks=rolls=0
    for base in subsets(tuple(range(5))):
        keep_sets=tuple(subsets(base))
        for n in range(5):
            for args in product(base,repeat=n):
                for required in keep_sets:
                    r=operand_plan(base,args,required)
                    picks+=r["picks"]
                    rolls+=r["rolls"]
                    operand_cases+=1
                output_plan(base,args)
                output_cases+=1
    # Hint movement is exercised independently with arbitrary main-stack
    # prefix lengths and consecutive pending labels in source order.
    hint_cases=0
    for n,k in product(range(6),range(6)):
        st=list(reversed(range(n)))+list(reversed(range(100,100+k)))
        for j in range(k):
            expected=100+j
            require(st[-1]==expected,"hint order")
            st.insert(0,st.pop())
        require(st==list(reversed(range(100,100+k)))+list(reversed(range(n))),
                "hint movement")
        hint_cases+=1
    return {"operand_plans":operand_cases,"output_plans":output_cases,
            "hint_configurations":hint_cases,"abstract_picks":picks,
            "abstract_rolls":rolls,"mismatches":0}


def audit(d,sources):
    require(set(sources)=={x["id"] for x in d["source_pins"]},"source inventory")
    require("let distance = pos + i;" in sources["compiler"],"operand offset")
    require("output_list_rev[i..].contains(&idx)" in sources["compiler"],"output collection condition")
    require("ScriptGenerator::Complex(f) => f(stack, options)" in sources["generator"],"complex generator boundary")
    require(d["status"]["production"]=="disabled","production disabled")
    return {"schema":"spiral-klvm04-receipt-v1",
            "source_pins_checked":len(sources),
            "source_anchors_checked":sum(len(x["anchors"]) for x in d["source_pins"]),
            "finite":finite_audit(),
            "source_output_collection":"inclusive_suffix_copy",
            "status":d["status"],"actual_compiler_correctness_proved":False,
            "native_fixtures_rerun":False}


if __name__=="__main__":
    d=json.loads((HERE/"source-ledger.json").read_text())
    print(json.dumps(audit(d,load_sources(d)),indent=2))

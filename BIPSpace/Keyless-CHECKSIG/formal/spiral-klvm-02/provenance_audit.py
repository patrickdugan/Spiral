"""Static provenance audit; reads pinned source text and receipt metadata only."""
from pathlib import Path
from urllib.parse import quote
from urllib.request import urlopen
import hashlib
import json
import re
from itertools import product

HERE = Path(__file__).resolve().parent


def require(ok, label):
    if not ok:
        raise ValueError(label)


def load_sources(ledger):
    sources={}
    for pin in ledger["source_pins"]:
        url="https://raw.githubusercontent.com/"+pin["repo"]+"/"+pin["ref"]+"/"+quote(pin["path"],safe="/")
        with urlopen(url,timeout=30) as r:
            data=r.read()
        blob=hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()
        require(blob==pin["blob"],"source mismatch: "+pin["id"])
        source=data.decode()
        require(all(a in source for a in pin["anchors"]),"source anchor mismatch: "+pin["id"])
        sources[pin["id"]]=source
    return sources


def schedule_audit(driver):
    calls=re.findall(r"super::(\w+)::generate_cs\(",driver)
    setup=[s for s in calls if s.startswith("part") and s!="part8_cleanup"]
    queries=[s for s in calls if s.startswith("per_query_part")]
    require(len(setup)==7 and len(queries)==8,"unexpected fixture stage families")
    require(calls==setup+queries+["part8_cleanup"],"unexpected stage order")
    require([int(re.match(r"part(\d+)",s)[1]) for s in setup]==list(range(1,8)),"setup ordering")
    require([int(re.match(r"per_query_part(\d+)",s)[1]) for s in queries]==list(range(1,9)),"query ordering")
    require("for i in 0..N_QUERIES" in driver,"missing query loop")
    return {"setup_stages":len(setup),"per_query_stages":len(queries),
            "query_groups":8,"cleanup_stages":1,
            "fixture_stages":len(setup)+8*len(queries)+1,
            "setup_modules":setup,"query_modules":queries,
            "stage_schedule_source_supported":True}


def abstract_access_audit():
    """Check only the exact-row abstraction, with no cryptographic hash model."""
    cases=0
    for n in range(5):
        for slots in product(range(2),repeat=n):
            for mem in product(range(2),repeat=2):
                expected=tuple((i,mem[i]) for i in slots)
                for values in product(range(2),repeat=n):
                    events=tuple(zip(slots,values))
                    closed=events==expected
                    coherent=all(v==mem[i] for i,v in events)
                    require(closed==coherent,"abstract exact-row mismatch")
                    cases+=1
    return {"exact_row_cases":cases,"mismatches":0}


def audit(ledger,sources):
    require(set(sources)=={s["id"] for s in ledger["source_pins"]},"source inventory")
    schedule=schedule_audit(sources["driver"])
    receipt=json.loads(sources["receipt"])
    require(schedule["fixture_stages"]==receipt["linked_core_transitions"]==72,"fixture stage count")
    require(receipt["consecutive_outpoint_and_spent_output_checks"]==71,"fixture link count")
    require(receipt["total_vectors"]==223,"fixture vector count")
    require("ldm.check()?;" in sources["cleanup"],"missing cleanup")
    require("unrestrained hint" in sources["constraint_num"],"missing source limitation")
    require("Check claimed sum against first and last instances." in sources["plonk"],"missing native TODO")
    require(ledger["decisions"]["production"]=="disabled","production must remain disabled")
    return {"schema":"spiral-klvm02-receipt-v1",
            "source_pins_checked":len(sources),
            "source_anchors_checked":sum(len(p["anchors"]) for p in ledger["source_pins"]),
            "schedule":schedule,
            "archived_fixture":{"transitions":72,"links":71,"vectors":223},
            "abstract_access_audit":abstract_access_audit(),
            "explicit_claimed_sum_limitation":True,
            "decisions":ledger["decisions"],
            "native_experiments_rerun":False,
            "actual_compiler_refinement_proved":False,
            "application_soundness_proved":False}


if __name__=="__main__":
    ledger=json.loads((HERE/"source-ledger.json").read_text())
    print(json.dumps(audit(ledger,load_sources(ledger)),indent=2))

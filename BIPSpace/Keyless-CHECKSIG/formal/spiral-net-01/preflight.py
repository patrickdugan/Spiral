"""Verify pinned source identities and archived evidence scope; no node calls."""
import hashlib
import json
from pathlib import Path
from urllib.parse import quote
from urllib.request import urlopen

HERE=Path(__file__).resolve().parent


def require(ok,label):
    if not ok:
        raise ValueError(label)


def source_check(d):
    src={}
    for p in d["source_pins"]:
        url="https://raw.githubusercontent.com/"+p["repo"]+"/"+p["ref"]+"/"+quote(p["path"],safe="/")
        with urlopen(url,timeout=30) as f:
            raw=f.read()
        blob=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
        require(blob==p["blob"],"source hash: "+p["id"])
        src[p["id"]]=raw.decode()
    return src


def audit(d,src):
    require(d["production"]=="disabled","production boundary")
    require(d["public_experimental_spends"]=="prohibited","public experiment boundary")
    require(d["public_observation"]=="read_only","public observation boundary")
    require(all(v=="not_run" for k,v in d["gates"].items() if k!="production"),"new result asserted in prep")
    require(set(src)=={p["id"] for p in d["source_pins"]},"source inventory")
    circle=json.loads(src["circle_receipt"])
    require(circle["linked_core_transitions"]==72 and circle["consecutive_outpoint_and_spent_output_checks"]==71,"historical stage scope")
    require(circle["total_vectors"]==223 and circle["sum_linked_transaction_weight"]==3437720,"historical fixture evidence")
    require("did not mine or broadcast a block" in circle["scope"],"interpreter versus chain scope")
    stock=json.loads(src["stock_testnet_receipt"])
    require(stock["network"]=="testnet4","archived stock receipt scope")
    for f,k in zip(d["testnet4_fixtures"],("fund","settle")):
        s=stock["stages"][k]
        for name in ("receipt","independent_inclusion"):
            for field in ("height","blockhash","txid"):
                require(f[field]==s[name][field],"historical testnet fixture: "+field)
    require("not active on any public network" in src["lab_readme"].replace("**",""),"public activation boundary")
    require("separate patched-regtest research demo" in src["stock_bitvm_readme"],"stock BitVM boundary")
    return {"schema":"spiral-net01-preflight-v1","source_pins_checked":len(src),
            "historical_circle_transitions":72,"historical_testnet4_fixtures":2,
            "new_network_tests_run":False,"production":"disabled",
            "public_observation":"read_only","gates":d["gates"]}


if __name__=="__main__":
    d=json.loads((HERE/"source-ledger.json").read_text())
    print(json.dumps(audit(d,source_check(d)),indent=2))

"""Read-only observations of fixed historical stock Testnet4 evidence.

This module never accesses wallets or submits transactions. It calls only
a fixed set of read methods on an explicit loopback RPC endpoint. A match
means that the selected node reported the archived transaction in its
active-chain block, not a new proof of payment or an experimental spend.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import time

HERE=Path(__file__).resolve().parent
ALLOWED={"getblockchaininfo","getnetworkinfo","getblockhash","getblockheader","getblock"}
GENESIS="00000000da84f2bafbbc53dee25a72ae507ff4914b867c565be350b0da8bf043"


class ObservationError(RuntimeError):
    pass


class RpcError(ObservationError):
    pass


def require(ok,label):
    if not ok:
        raise ObservationError(label)


def cli_digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def make_rpc(cli,datadir,port,expected_digest):
    require(cli.is_absolute() and cli.is_file(),"explicit installed bitcoin-cli required")
    require(datadir.is_absolute() and datadir.is_dir(),"explicit existing datadir required")
    require(1<=port<=65535,"RPC port")
    actual=cli_digest(cli)
    require(actual==expected_digest.lower(),"CLI identity mismatch")
    prefix=[str(cli),"-testnet4","-datadir="+str(datadir),
            "-rpcconnect=127.0.0.1","-rpcport="+str(port)]
    def rpc(method,*args):
        require(method in ALLOWED,"RPC outside read-only allowlist")
        try:
            r=subprocess.run(prefix+[method]+[str(x) for x in args],
                             capture_output=True,text=True,timeout=30,check=False)
        except (OSError,subprocess.TimeoutExpired) as exc:
            raise RpcError("read RPC unavailable: "+method) from exc
        if r.returncode!=0:
            # Do not disclose raw stderr, credentials or data directory.
            raise RpcError("read RPC failed: "+method)
        # bitcoin-cli prints bare hash strings rather than JSON strings.
        if method=="getblockhash":
            return r.stdout.strip()
        try:
            return json.loads(r.stdout)
        except ValueError as exc:
            raise RpcError("invalid JSON from "+method) from exc
    return rpc,actual


def observe(rpc,fixtures,identity):
    chain=rpc("getblockchaininfo")
    require(chain.get("chain")=="testnet4","unexpected chain")
    require(rpc("getblockhash",0)==GENESIS,"Testnet4 genesis mismatch")
    network=rpc("getnetworkinfo")
    tip={"height":chain["blocks"],"headers":chain["headers"],
         "hash":chain["bestblockhash"],"chainwork":chain["chainwork"],
         "initialblockdownload":chain["initialblockdownload"],
         "pruned":chain["pruned"],"connections":network["connections"],
         "version":network["version"],"subversion":network["subversion"]}
    rows=[]
    for f in fixtures:
        row=dict(f)
        if tip["height"]<f["height"]:
            row["status"]="height_unavailable"
        elif rpc("getblockhash",f["height"])!=f["blockhash"]:
            row["status"]="active_block_differs"
        else:
            h=rpc("getblockheader",f["blockhash"])
            require(h["hash"]==f["blockhash"] and h["height"]==f["height"],
                    "header identity differs")
            row["reported_confirmations"]=h["confirmations"]
            if h["confirmations"]<1:
                row["status"]="active_chain_unconfirmed"
            else:
                try:
                    b=rpc("getblock",f["blockhash"],1)
                except RpcError:
                    row["status"]="header_match_body_unavailable"
                else:
                    require(b["hash"]==f["blockhash"] and b["height"]==f["height"],
                            "block identity differs")
                    row["status"]="transaction_reported_in_block" if f["txid"] in b["tx"] else "transaction_missing"
            # Recheck the height mapping after the body read.
            if rpc("getblockhash",f["height"])!=f["blockhash"]:
                row["status"]="active_chain_changed_during_read"
        rows.append(row)
    end=rpc("getblockchaininfo")
    require(end.get("chain")=="testnet4","chain changed during read")
    # An advancing tip is not itself a reorg. Recheck every archived height.
    for row in rows:
        if row["status"] in ("transaction_reported_in_block","header_match_body_unavailable"):
            if end["blocks"]<row["height"] or rpc("getblockhash",row["height"])!=row["blockhash"]:
                row["status"]="active_chain_changed_during_read"
    return {"schema":"spiral-net01-observation-v1","observed_unix":int(time.time()),
            "chain":"testnet4","genesis":GENESIS,"cli_sha256":identity,
            "node_start":tip,"node_end":{"height":end["blocks"],"hash":end["bestblockhash"]},
            "fixtures":rows,
            "all_transaction_membership_reported":all(r["status"]=="transaction_reported_in_block" for r in rows),
            "node_reports_caught_up":not tip["initialblockdownload"] and tip["height"]==tip["headers"] and tip["connections"]>0,
            "wallet_accessed":False,"broadcast_attempted":False,
            "scope":"single node read-only observation; not independent cryptographic inclusion verification"}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cli",type=Path,required=True)
    p.add_argument("--datadir",type=Path,required=True)
    p.add_argument("--rpcport",type=int,required=True)
    p.add_argument("--expected-cli-sha256",required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    require(not a.output.exists(),"output already exists")
    ledger=json.loads((HERE/"source-ledger.json").read_text())
    rpc,identity=make_rpc(a.cli,a.datadir,a.rpcport,a.expected_cli_sha256)
    report=observe(rpc,ledger["testnet4_fixtures"],identity)
    with a.output.open("x") as f:
        json.dump(report,f,indent=2)
        f.write("\n")
    print(json.dumps({"output":str(a.output),"statuses":[r["status"] for r in report["fixtures"]],
                      "node_reports_caught_up":report["node_reports_caught_up"]},indent=2))


if __name__=="__main__":
    main()

import copy
import json
import unittest
from pathlib import Path
from observe_testnet4 import ALLOWED,GENESIS,ObservationError,RpcError,observe
from preflight import audit,source_check,HERE

D=json.loads((HERE/"source-ledger.json").read_text())


class Fake:
    def __init__(self,chain="testnet4",genesis=GENESIS,pruned=False):
        self.chain=chain
        self.genesis=genesis
        self.pruned=pruned
        self.blocks={f["height"]:f for f in D["testnet4_fixtures"]}
        self.calls=[]
        self.change=False
        self.missing=False

    def __call__(self,m,*args):
        self.calls.append((m,args))
        assert m in ALLOWED
        if m=="getblockchaininfo":
            return {"chain":self.chain,"blocks":200000,"headers":200000,
                    "bestblockhash":"tip","chainwork":"00ab","initialblockdownload":False,"pruned":self.pruned}
        if m=="getnetworkinfo":
            return {"connections":2,"version":310100,"subversion":"/Satoshi:31.1.0/"}
        if m=="getblockhash":
            if args[0]==0:return self.genesis
            if self.change:return "changed"
            return self.blocks[args[0]]["blockhash"]
        f=next(x for x in self.blocks.values() if x["blockhash"]==args[0])
        if m=="getblockheader":
            return {"hash":f["blockhash"],"height":f["height"],"confirmations":200001-f["height"]}
        if m=="getblock":
            if self.pruned:raise RpcError("body unavailable")
            return {"hash":f["blockhash"],"height":f["height"],"tx":[] if self.missing else [f["txid"]]}
        raise AssertionError(m)


class ObserverTests(unittest.TestCase):
    def test_observation(self):
        f=Fake()
        r=observe(f,D["testnet4_fixtures"],"test-cli")
        self.assertTrue(r["all_transaction_membership_reported"])
        self.assertTrue(r["node_reports_caught_up"])
        self.assertFalse(r["wallet_accessed"])
        self.assertFalse(r["broadcast_attempted"])
        self.assertTrue(all(m in ALLOWED for m,_ in f.calls))

    def test_wrong_chain(self):
        with self.assertRaises(ObservationError):
            observe(Fake(chain="signet"),D["testnet4_fixtures"],"test")

    def test_wrong_genesis(self):
        with self.assertRaises(ObservationError):
            observe(Fake(genesis="wrong"),D["testnet4_fixtures"],"test")

    def test_pruned_is_not_membership(self):
        r=observe(Fake(pruned=True),D["testnet4_fixtures"],"test")
        self.assertFalse(r["all_transaction_membership_reported"])
        self.assertEqual({v["status"] for v in r["fixtures"]},{"header_match_body_unavailable"})

    def test_active_block_differs(self):
        f=Fake()
        f.change=True
        r=observe(f,D["testnet4_fixtures"],"test")
        self.assertEqual({v["status"] for v in r["fixtures"]},{"active_block_differs"})

    def test_missing_transaction(self):
        f=Fake()
        f.missing=True
        r=observe(f,D["testnet4_fixtures"],"test")
        self.assertEqual({v["status"] for v in r["fixtures"]},{"transaction_missing"})

    def test_reorg_during_read(self):
        f=Fake()
        def rpc(m,*args):
            r=f(m,*args)
            if m=="getblock":
                f.change=True
            return r
        r=observe(rpc,D["testnet4_fixtures"],"test")
        self.assertEqual(r["fixtures"][0]["status"],"active_chain_changed_during_read")
        self.assertFalse(r["all_transaction_membership_reported"])


class PreflightTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src=source_check(D)

    def test_historical_pins(self):
        r=audit(D,self.src)
        self.assertEqual(r["source_pins_checked"],9)
        self.assertFalse(r["new_network_tests_run"])

    def test_scope_guard(self):
        d=copy.deepcopy(D)
        d["public_observation"]="broadcast"
        with self.assertRaises(ValueError):
            audit(d,self.src)


if __name__=="__main__":
    unittest.main()

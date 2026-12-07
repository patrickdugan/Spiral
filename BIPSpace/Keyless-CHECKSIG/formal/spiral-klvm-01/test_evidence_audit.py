import unittest
import copy
import json
from evidence_audit import HERE, load_sources, audit, audit_circle, audit_iob


class EvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ledger=json.loads((HERE/"evidence-ledger.json").read_text())
        cls.src=load_sources(cls.ledger)
        cls.r=audit(cls.ledger,cls.src)

    def test_source_inventory(self):
        self.assertEqual(self.r["source_pins_checked"],7)

    def test_chain_accounting(self):
        c=self.r["circle"]
        self.assertEqual(c["stages"],72)
        self.assertEqual(c["links"],71)
        self.assertEqual(c["vectors"],223)
        self.assertEqual(c["wrapper_script_bytes"],165743)
        self.assertEqual(c["initial_stack_headroom"],29)
        self.assertEqual(c["terminal_value_sats"],9280000)

    def test_reject_bad_accounting_receipt(self):
        c=json.loads(self.src["circle"])
        c["terminal_value_sats"]+=1
        with self.assertRaises(ValueError):
            audit_circle(c)

    def test_host_approval_scope(self):
        r=self.r["iob"]
        self.assertTrue(r["host_m16_only"])
        self.assertTrue(r["separately_funded_copy_accepted"])
        self.assertFalse(r["global_claim_history_established"])

    def test_reject_scope_promotion(self):
        c=json.loads(self.src["iob_receipt"])
        c["approval"]["verification"]="onchain-M16"
        with self.assertRaises(ValueError):
            audit_iob(c)

    def test_production_disabled(self):
        d=copy.deepcopy(self.ledger)
        d["gates"]["production"]="enabled"
        with self.assertRaises(ValueError):
            audit(d,self.src)

    def test_boundaries(self):
        self.assertFalse(self.r["native_experiments_rerun"])
        self.assertFalse(self.r["cryptographic_soundness_proved"])
        self.assertFalse(self.r["nova"]["integrated_l1_proof"])
        self.assertFalse(self.r["circle"]["complete_block_replay_established"])


if __name__=="__main__":
    unittest.main()

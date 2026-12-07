import copy
import json
import unittest
from provenance_audit import HERE,load_sources,audit,schedule_audit,abstract_access_audit


class ProvenanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ledger=json.loads((HERE/"source-ledger.json").read_text())
        cls.src=load_sources(cls.ledger)
        cls.result=audit(cls.ledger,cls.src)

    def test_pins(self):
        self.assertEqual(self.result["source_pins_checked"],21)

    def test_fixture_schedule(self):
        s=self.result["schedule"]
        self.assertEqual((s["setup_stages"],s["per_query_stages"],s["query_groups"],s["cleanup_stages"]),(7,8,8,1))
        self.assertEqual(s["fixture_stages"],72)

    def test_missing_cleanup_rejected(self):
        s=self.src["driver"].replace("super::part8_cleanup::generate_cs(","missing::generate_cs(")
        with self.assertRaises(ValueError):
            schedule_audit(s)

    def test_abstract_access(self):
        self.assertEqual(abstract_access_audit(),{"exact_row_cases":1364,"mismatches":0})

    def test_application_claim_scope(self):
        self.assertTrue(self.result["explicit_claimed_sum_limitation"])
        self.assertFalse(self.result["application_soundness_proved"])
        self.assertFalse(self.result["actual_compiler_refinement_proved"])

    def test_production_gate(self):
        d=copy.deepcopy(self.ledger)
        d["decisions"]["production"]="enabled"
        with self.assertRaises(ValueError):
            audit(d,self.src)

    def test_no_native_execution(self):
        self.assertFalse(self.result["native_experiments_rerun"])


if __name__=="__main__":
    unittest.main()

import copy
import json
import unittest
from typed_audit import HERE, P, WIDTHS, audit, read_sources, source_layout, encode, decode, layout_audit


class TypedAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ledger = json.loads((HERE/"source-ledger.json").read_text())
        cls.sources = read_sources(cls.ledger)
        cls.result = audit(cls.ledger, cls.sources)

    def test_source_pins(self):
        self.assertEqual(self.result["source_pins_checked"], 12)

    def test_exact_coordinate_order(self):
        self.assertEqual(encode("cm31", (1, 2)), (2, 1))
        self.assertEqual(encode("qm31", (1, 2, 3, 4)), (4, 3, 2, 1))
        self.assertEqual(decode("qm31", (4, 3, 2, 1)), (1, 2, 3, 4))
        self.assertEqual(self.result["source_layout"], self.ledger["logical_layout"])

    def test_logical_roundtrips(self):
        self.assertEqual(layout_audit(), {"logical_roundtrips": 93, "mismatches": 0})

    def test_reject_invalid_logical_coordinates(self):
        for row in ((P,), (-1,), (True,), (), (0,0)):
            with self.assertRaises(ValueError):
                decode("m31", row)

    def test_layout_change_rejected(self):
        d = copy.deepcopy(self.ledger)
        d["logical_layout"]["cm31"].reverse()
        with self.assertRaises(ValueError):
            audit(d,self.sources)

    def test_public_boundary_scope(self):
        self.assertTrue(self.result["explicit_public_boundary_limitation"])
        self.assertFalse(self.result["cryptographic_soundness_proved"])
        self.assertFalse(self.result["runtime_byte_refinement_proved"])

    def test_production_disabled(self):
        d = copy.deepcopy(self.ledger)
        d["gate_status"]["production"] = "enabled"
        with self.assertRaises(ValueError):
            audit(d,self.sources)


if __name__ == "__main__":
    unittest.main()

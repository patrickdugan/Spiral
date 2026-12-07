import copy
import json
import unittest
from arithmetic_audit import HERE,P,load_sources,audit,source_contract,encode_num,decode_num,replay


class ArithmeticAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d=json.loads((HERE/"source-ledger.json").read_text())
        cls.src=load_sources(cls.d)
        cls.r=audit(cls.d,cls.src)

    def test_source_pins(self):
        self.assertEqual(self.r["source_pins_checked"],6)
        self.assertEqual(self.r["source_bodies_matched"],4)

    def test_boundary_arithmetic(self):
        for a,b,expected in ((0,0,0),(P-1,1,0),(P-1,P-1,P-2),(0,P-1,P-1)):
            self.assertEqual(replay(a,b,(b"opaque",))[0],expected)

    def test_strict_numeric_reference(self):
        for x in (0,1,-1,127,128,-128,255,-255,P,-P):
            self.assertEqual(decode_num(encode_num(x)),x)
        for raw in (b"\x00",b"\x80",b"\x01\x00",b"\x00"*5):
            with self.assertRaises(ValueError):
                decode_num(raw)

    def test_input_contract(self):
        for a,b in ((-1,0),(P,0),(0,P),(0,-1)):
            with self.assertRaises(ValueError):
                replay(a,b)

    def test_source_mutation_rejected(self):
        with self.assertRaises(ValueError):
            source_contract(self.src["gadget"].replace("OP_ADD\n        m31_adjust","OP_SUB\n        m31_adjust",1))

    def test_finite_audit(self):
        f=self.r["finite"]
        self.assertEqual(f["pairs"],8633)
        self.assertEqual(f["negative_adjust_cases"]+f["nonnegative_adjust_cases"],8633)
        self.assertEqual(f["minimum_numeric_intermediate"],-P)
        self.assertEqual(f["maximum_numeric_intermediate"],P)
        self.assertEqual(f["peak_local_stack_items"],3)
        self.assertEqual(f["mismatches"],0)

    def test_scope(self):
        self.assertFalse(self.r["native_gadget_executed"])
        self.assertFalse(self.r["core_runtime_correspondence_proved"])
        d=copy.deepcopy(self.d)
        d["contracts"]["production"]="enabled"
        with self.assertRaises(ValueError):
            audit(d,self.src)


if __name__=="__main__":
    unittest.main()

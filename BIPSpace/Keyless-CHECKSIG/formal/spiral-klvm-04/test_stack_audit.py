import copy
import json
import unittest
from stack_audit import HERE,load_sources,audit,operand_plan,output_plan


class StackTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d=json.loads((HERE/"source-ledger.json").read_text())
        cls.src=load_sources(cls.d)
        cls.r=audit(cls.d,cls.src)

    def test_source_pins(self):
        self.assertEqual(self.r["source_pins_checked"],4)

    def test_repeated_operands(self):
        r=operand_plan((0,2,4),(2,4,2),())
        self.assertEqual((r["picks"],r["rolls"],r["live"]),(1,2,(0,)))

    def test_later_use_or_output(self):
        r=operand_plan((0,2,4),(4,4,2),(4,))
        self.assertEqual((r["picks"],r["rolls"],r["live"]),(2,1,(0,4)))

    def test_output_order_and_duplicates(self):
        self.assertEqual(output_plan((0,2,4),(2,4,2,0)),[0,2,4,2])
        self.assertEqual(output_plan((0,),()),[])

    def test_missing_slot_rejected(self):
        with self.assertRaises(ValueError):
            operand_plan((0,2),(4,),())
        with self.assertRaises(ValueError):
            output_plan((0,2),(4,))

    def test_finite_audit(self):
        r=self.r["finite"]
        self.assertEqual(r["operand_plans"],63243)
        self.assertEqual(r["output_plans"],4032)
        self.assertEqual(r["hint_configurations"],36)
        self.assertEqual(r["mismatches"],0)

    def test_scope(self):
        self.assertFalse(self.r["actual_compiler_correctness_proved"])
        self.assertFalse(self.r["native_fixtures_rerun"])
        d=copy.deepcopy(self.d)
        d["status"]["production"]="enabled"
        with self.assertRaises(ValueError):
            audit(d,self.src)


if __name__=="__main__":
    unittest.main()

import unittest
from extension_fields import corpus,report,source_check,WIDTH,P
from arithmetic_audit import decode_num

class FieldTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c=corpus()
    def test_counts(self):
        self.assertEqual(len(self.c["rows"]),19518)
        r=report(self.c)
        self.assertEqual([v["cases"] for v in r.values()],[1105,1105,1033,7585,7585,1105])
    def test_coordinate_order(self):
        for r in self.c["rows"]:
            n=WIDTH[r["kind"]]
            x=[decode_num(bytes.fromhex(t)) for t in r["input"]]
            self.assertEqual(x[:n],r["a"][::-1])
            if r["b"] is not None:
                self.assertEqual(x[n:],r["b"][::-1])
            self.assertEqual([decode_num(bytes.fromhex(t)) for t in r["output"]],r["expected"][::-1])
    def test_residue_contract(self):
        for r in self.c["rows"]:
            a,b=r["a"],r["b"]
            want=[(-x)%P for x in a] if b is None else [(x+y if r["op"]=="add" else x-y)%P for x,y in zip(a,b)]
            self.assertEqual(want,r["expected"])
            self.assertTrue(all(0<=x<P for x in want))
    def test_sources(self):
        self.assertEqual(source_check()["source_pins"],4)
    def test_repeatable(self):
        self.assertEqual(self.c,corpus())

if __name__=="__main__":
    unittest.main()

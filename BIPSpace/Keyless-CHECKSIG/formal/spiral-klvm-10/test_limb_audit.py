import unittest
from limb_audit import corpus,lookup_audit,row,report,TABLE,P

class LimbAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c=corpus()
    def test_table(self):
        self.assertEqual(len(TABLE),513)
        self.assertEqual(TABLE[-1],65536)
        self.assertEqual(lookup_audit(),65536)
    def test_canonical_cases(self):
        self.assertEqual(len(self.c["rows"]),8633)
        for r in self.c["rows"]:
            self.assertEqual(r["expected"],r["a"]*r["b"]%P)
            self.assertEqual(len(r["hints"]),9)
    def test_batch_counts(self):
        self.assertEqual(sum(len(g) for g in self.c["groups"].values()),8673)
        self.assertEqual(sum(int(n)*len(g) for n,g in self.c["groups"].items()),9129)
    def test_boundaries(self):
        for a,b in ((0,0),(1,P-1),(P-1,P-1),(P//2,P//2)):
            self.assertEqual(row(a,b)["expected"],a*b%P)
    def test_source_pins(self):
        self.assertEqual(report(self.c)["source_pins"],6)

if __name__=="__main__":
    unittest.main()

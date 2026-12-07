import unittest
from multiplication_audit import corpus,replay,digits_of,report,P

class MultiplicationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c=corpus()
    def test_counts(self):
        self.assertEqual(len(self.c["products"]),8633)
        self.assertEqual(len(self.c["bits"]),8213)
    def test_boundaries(self):
        for a,b in ((0,0),(P-1,P-1),(P-1,1),(1,P-1),(P//2,P//2)):
            self.assertEqual(replay(a,b)[0],a*b%P)
    def test_all_bit_transitions(self):
        for i in range(31):
            for j in (-1,0,1):
                b=(1<<i)+j
                if 0<=b<P:
                    bits,digits=digits_of(b)
                    self.assertEqual(len(bits),31)
                    self.assertEqual(len(digits),16)
                    self.assertLessEqual(digits[0],1)
                    self.assertEqual(sum(x<<(30-k) for k,x in enumerate(bits)),b)
    def test_range(self):
        for r in self.c["products"]:
            self.assertEqual(r["expected"],r["a"]*r["b"]%P)
            self.assertTrue(0<=r["expected"]<P)
    def test_sources(self):
        self.assertEqual(report(self.c)["source"],{"source_pins":6,"multiplier_anchors":8})

if __name__=="__main__":
    unittest.main()

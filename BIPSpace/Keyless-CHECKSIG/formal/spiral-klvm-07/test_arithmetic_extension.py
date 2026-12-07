import unittest
from arithmetic_extension import corpus,report,replay,source_check,P

class ExtensionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c=corpus()

    def test_source(self):
        self.assertEqual(source_check(),{"source_pins":6,"source_bodies":3,"wrappers":2})

    def test_sub_contract(self):
        for a,b in ((0,0),(0,P-1),(P-1,0),(1,P-1),(P-1,P-1)):
            self.assertEqual(replay("sub",a,b)["expected"],(a-b)%P)

    def test_neg_contract(self):
        for a in (0,1,P-1,P//2):
            self.assertEqual(replay("neg",a)["expected"],(-a)%P)

    def test_corpus(self):
        r=report(self.c)
        self.assertEqual((r["sub"]["cases"],r["neg"]["cases"]),(8633,8213))
        self.assertEqual((r["sub"]["boundary"],r["neg"]["boundary"]),(441,21))
        self.assertEqual((r["sub"]["seeded"],r["neg"]["seeded"]),(8192,8192))
        self.assertEqual(len(self.c["negative"]),11)

    def test_stack_and_width(self):
        for r in self.c["rows"]:
            arity=2 if r["op"]=="sub" else 1
            self.assertEqual(r["input"][:-arity],r["output"][:-1])
            self.assertEqual(r["peak"],len(r["input"])-arity+3)

    def test_reference_domain(self):
        for op,a,b in (("neg",-1,None),("neg",P,None),("sub",0,P),("sub",P,0)):
            with self.assertRaises(ValueError):
                replay(op,a,b)

if __name__=="__main__":
    unittest.main()

import hashlib
import unittest
from native_corpus import corpus, canonical_json, P

class NativeCorpusTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c=corpus()

    def test_cardinality(self):
        r=self.c["rows"]
        self.assertEqual(len(r),8633)
        self.assertEqual(sum(x["class"]=="boundary" for x in r),441)
        self.assertEqual(sum(x["class"]=="seeded" for x in r),8192)

    def test_arithmetic(self):
        for r in self.c["rows"]:
            self.assertTrue(0<=r["a"]<P and 0<=r["b"]<P)
            self.assertEqual(r["expected"],(r["a"]+r["b"])%P)

    def test_frame(self):
        for r in self.c["rows"]:
            self.assertEqual(r["input"][:-2],r["output"][:-1])
            self.assertEqual(r["peak"],len(r["input"])+1)

    def test_negative_inventory(self):
        self.assertEqual(len(self.c["negative"]),6)
        self.assertEqual(len({x["label"] for x in self.c["negative"]}),6)

    def test_repeatable(self):
        self.assertEqual(hashlib.sha256(canonical_json(self.c)).digest(),
                         hashlib.sha256(canonical_json(corpus())).digest())

if __name__=="__main__":
    unittest.main()

import itertools
import math
import unittest
from model import decode, Scorer, train
from evaluate import evaluate
from scribe import analyze


class Core(unittest.TestCase):
    docs=[{"id":"one","author":"Red","paragraphs":["one two one."]},{"id":"two","author":"Blue","paragraphs":["a blue moon?"]}]

    def test_optimum(self):
        rows = [{"A":-10,"B":-6,"C":-7},{"A":-1,"B":-6,"C":-5},{"A":-9,"B":-20,"C":-7}]
        for cost in (0,2,7,50):
            def score(path):
                return sum(row[a] for a,row in zip(path,rows))-cost*sum(x!=y for x,y in zip(path,path[1:]))
            self.assertEqual(score(decode(rows,cost)),max(score(p) for p in itertools.product(rows[0],repeat=len(rows))))

    def test_oov(self):
        model=train(self.docs)
        self.assertTrue(all(math.isfinite(v) for v in Scorer(model).row("雪 ❄").values()))
        self.assertEqual(analyze(model,"雪\r\n \r\n雪".encode(),6)["paragraphs"][1]["unknown_characters"],1)

    def test_validation(self):
        with self.assertRaises(ValueError): train(self.docs[:1])
        with self.assertRaises(ValueError): train(self.docs+self.docs)
        with self.assertRaises(ValueError): evaluate(self.docs,self.docs)
        with self.assertRaises(ValueError): evaluate(self.docs,[dict(self.docs[0],id="three")])
        for invalid in [float("nan"),float("inf"),-1]:
            with self.assertRaises(ValueError): decode([{"x":-2}],invalid)
        with self.assertRaises(ValueError): analyze(train(self.docs),b"   \n",6)

if __name__ == "__main__": unittest.main()

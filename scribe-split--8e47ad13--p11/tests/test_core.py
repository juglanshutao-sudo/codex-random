import itertools
import math
import unittest
from model import decode, review_path, Scorer, train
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

    def test_competing_paths(self):
        cases = [[{"A":-5,"B":-1},{"A":-1,"B":-2},{"A":-6,"B":-2}], [{"A":0,"B":0,"C":0}]]
        for rows in cases:
            for cost in (0,3,100):
                path,gaps = review_path(rows,cost)
                scores = {p:sum(r[a] for r,a in zip(rows,p))-cost*sum(a!=b for a,b in zip(p,p[1:]))
                          for p in itertools.product(rows[0],repeat=len(rows))}
                for i,(other,gap) in enumerate(gaps):
                    runner = max(s for p,s in scores.items() if p[i]!=path[i])
                    self.assertEqual(scores[tuple(path)]-runner,gap)
                    self.assertEqual(max(s for p,s in scores.items() if p[i]==other),runner)

    def test_oov(self):
        model=train(self.docs)
        self.assertTrue(all(math.isfinite(v) for v in Scorer(model).row("雪 ❄").values()))
        self.assertEqual(analyze(model,"雪\r\n \r\n雪".encode(),6)["paragraphs"][1]["unknown_characters"],1)

    def test_pair_coverage(self):
        held=[dict(self.docs[0],id="x",paragraphs=["aaa"]),dict(self.docs[1],id="y",paragraphs=["bbb"])]
        for invalid in [held+[dict(held[0],id="z")], held+[dict(held[0],id="z",author="Extra")],
                        [held[0],dict(held[1],paragraphs=["bbb","ccc"])]]:
            with self.assertRaises(ValueError): evaluate(self.docs,invalid)
        with self.assertRaises(ValueError): train([self.docs[0],dict(self.docs[1],author="?")])

    def test_validation(self):
        with self.assertRaises(ValueError): train(self.docs[:1])
        with self.assertRaises(ValueError): train(self.docs+self.docs)
        with self.assertRaises(ValueError): evaluate(self.docs,self.docs)
        with self.assertRaises(ValueError): evaluate(self.docs,[dict(self.docs[0],id="three")])
        for invalid in [float("nan"),float("inf"),-1]:
            with self.assertRaises(ValueError): decode([{"x":-2}],invalid)
        with self.assertRaises(ValueError): analyze(train(self.docs),b"   \n",6)

if __name__ == "__main__": unittest.main()

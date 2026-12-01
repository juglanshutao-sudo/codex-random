import itertools
import json
import tempfile
import unittest
from pathlib import Path
from court import Hearing, claim_id, generate, restore, save


def valid_in(order, fact):
    # Independent event-order representation, unlike engine's event->time tuple.
    a=order.index(fact.a)
    if fact.op=="at":return a==fact.b
    if fact.op=="not":return a!=fact.b
    b=order.index(fact.b)
    return a<b if fact.op=="before" else a+1==b


def certificates(case):
    worlds=list(itertools.permutations(range(len(case["events"]))))
    for i, claim in enumerate(case["claims"]):
        compatible=[w for w in worlds if valid_in(w,claim)]
        for size in range(1,len(case["records"])+1):
            solutions=[]
            for selection in itertools.combinations(enumerate(case["records"]),size):
                if not any(all(valid_in(w,f) for _,f in selection) for w in compatible):
                    solutions.append([j for j,_ in selection])
            if solutions:
                yield i, solutions
                break


class CourtTest(unittest.TestCase):
    def test_generator(self):
        for seed in range(28):
            for stage in (1,2,3):
                case=generate(seed,stage)
                matches=list(certificates(case))
                self.assertEqual(len(matches),1)
                self.assertEqual(len(matches[0][1][0]),case["goal"])

    def test_appeal_and_replay(self):
        g=Hearing(-3)
        for stage in (1,2,3):
            i,chains=next(certificates(g.case))
            args=[f"R{j+1}" for j in chains[0]]
            cmd="file "+" ".join([claim_id(i)]+args)
            self.assertIn("须先",g.act(cmd))
            g.act(f"ask W{i//2+1}")
            for arg in args:g.act("read "+arg)
            self.assertIn("撤回",g.act(cmd))
            with tempfile.TemporaryDirectory() as d:
                path=Path(d)/"case.json"
                save(g,path)
                reopened=restore(path)
                self.assertEqual(reopened.act("board"),g.act("board"))
                self.assertEqual(reopened.scores,g.scores)
            g.act("next")
        self.assertIn("9/9",g.ending())

    def test_wrong_and_insufficient(self):
        for fail in (True,False):
            g=Hearing(8)
            i,chains=next(certificates(g.case))
            if fail:i=(i+1)%8
            j=chains[0][0]
            g.act(f"read R{j+1}")
            g.act(f"ask W{i//2+1}")
            answer=g.act(f"file {claim_id(i)} R{j+1}")
            self.assertIn("可行钟序",answer)
            self.assertIn("驳回" if fail else "证据不足",answer)

    def test_corrupt_save(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"broken"
            path.write_text(json.dumps({"version":1,"seed":1,"actions":["next"]}))
            with self.assertRaises(ValueError):restore(path)

from dataclasses import replace
import io
import itertools
import json
import pathlib
import random
import subprocess
import sys
import unittest

import toll


def brute_cost(jobs):
    return sum(sum(j.actual for j in jobs[:i+1]) * x.weight for i,x in enumerate(jobs))


class TollTest(unittest.TestCase):
    def test_exhaustive(self):
        r = random.Random(331)
        for n in range(1, 7):
            js = [toll.Job(str(i),r.randrange(1, 15),r.randrange(1,15),r.randrange(1,10)) for i in range(n)]
            opt = min(brute_cost(s) for s in itertools.permutations(js))
            for s in itertools.permutations(js):
                with self.subTest(n=n, order=tuple(j.id for j in s)):
                    cert = toll.certificate(s, "input", 2)
                    self.assertEqual(cert["optimal_completion"], opt)
                    self.assertEqual(cert["regret"], brute_cost(s)-opt)
                    total, count, all_pairs = toll.pair_ledger(s, n*n)
                    self.assertEqual((cert["regret"],cert["strict_inversions"]), (total,count))
                    self.assertEqual(len(cert["witnesses"]), min(2,count))
                    for witness in cert["witnesses"]:
                        self.assertIn(witness,all_pairs)
                    self.assertEqual(sum(j["avoidable_cost"] for j in cert["schedule"]), total)

    def test_ties_and_precision(self):
        t = 2**100
        js = [toll.Job("a", t+1, t, t), toll.Job("b", t, t, t)]
        self.assertEqual(toll.certificate(js,"predicted",0)["regret"],t)
        self.assertEqual([j.id for j in toll.order(js,"predicted")],["a","b"])
        ties = [toll.Job("c",2,100,1),toll.Job("d",4,1,2)]
        self.assertEqual(toll.certificate(ties,"predicted",100)["strict_inversions"],0)

    def test_isolated_repairs(self):
        rng = random.Random(3391)
        for _ in range(100):
            jobs = [toll.Job(str(i),rng.randint(1,12),rng.randint(1,8),rng.randint(1,5))
                    for i in range(14)]
            before = brute_cost(toll.order(jobs, "predicted"))
            for row in toll.isolated_repairs(jobs):
                changed = [replace(j, estimate=j.actual) if j.id == row["id"] else j for j in jobs]
                after = toll.order(changed, "predicted")
                self.assertEqual(row["cost_change"], brute_cost(after)-before)
                self.assertEqual(after[row["new_index"]].id,row["id"])

    def test_csv(self):
        header="id,actual,estimate,weight\n"
        for body in ["", "A,1,2,0", "a,2,3", "a,2,3,4,x", "a,1,1,1\na,2,3,4", "a,2.0,2,1"]:
            with self.subTest(body=body), self.assertRaises(ValueError):
                toll.read_tape(io.StringIO(header+body))
        one=toll.read_tape(io.StringIO(header+'"press, big",4,5,6'))
        self.assertEqual(one[0].id, "press, big")

    def test_cli(self):
        base = pathlib.Path(__file__).resolve().parent
        cmd = [sys.executable,str(base/"toll.py"),str(base/"examples/press.csv")]
        out = json.loads(subprocess.check_output(cmd))
        self.assertEqual((out["regret"],out["strict_inversions"]),(18,2))
        res = subprocess.run(cmd+["--witnesses","-1"],capture_output=True)
        self.assertEqual(res.returncode,2)


if __name__ == "__main__":
    unittest.main()

import json
import subprocess
import sys
import unittest
from pathlib import Path

import numpy as np

from study import simulate
from valley import REGIONS, block_scores, contrast, cutoff, decide, describe, evaluate, validated_counts

ROOT = Path(__file__).parent


class ValleyTests(unittest.TestCase):
    def test_independent_pilot(self):
        self.assertAlmostEqual(float(contrast(12,3,2,2)), 3/np.sqrt(7/3))
        self.assertAlmostEqual(float(contrast(8,4,4,2)), 0)

    def test_exchange_and_holdout(self):
        a,b,*_ = simulate(48,8,12,8)
        scores, details = evaluate(a,b)
        reverse, _ = evaluate(b,a)
        np.testing.assert_array_equal(scores, reverse)
        i,j,k,l = REGIONS[details[0][0]]
        counts = b[0]
        mid = counts[j:k].sum()
        independently = min(contrast(counts[i:j].sum(),j-i,mid,k-j),
                            contrast(counts[k:l].sum(),l-k,mid,k-j))
        self.assertAlmostEqual(details[3][0],independently)

    def test_segments(self):
        counts = np.array([[1]*8+[20]*8+[1]*8+[20]*8])
        score, edges = block_scores(counts)
        self.assertEqual(edges,[[0,8,16,24,32]])
        self.assertGreater(score[0],10)
        zero = np.zeros((1,32), dtype=int)
        np.testing.assert_array_equal(evaluate(zero,zero)[0], [[0,0,0]])

    def test_discrete_threshold(self):
        tied = np.zeros(999)
        u = np.arange(999)/1000
        edge = cutoff(tied,u)
        self.assertEqual(edge,[0,.949])
        self.assertEqual(decide(tied,u,edge).sum(),49)

    def test_errors(self):
        for v in ([True]*32, [-1]*32,[0.3]*32,[0]*33, None):
            with self.assertRaises(ValueError):
                validated_counts(v)

    def test_demo_and_error_exit(self):
        def cli(name):
            return subprocess.run([sys.executable,"-B",str(ROOT/"valley.py"),str(ROOT/"demo"/name)],
                                  capture_output=True, text=True)
        ok = cli("pulses.json")
        self.assertEqual(ok.returncode,0)
        self.assertEqual(json.loads(ok.stdout), json.loads((ROOT/"demo/expected.json").read_text()))
        bad = cli("invalid.json")
        self.assertEqual(bad.returncode,2)
        self.assertIn("list of 32 integers",bad.stderr)

    def test_case_replays(self):
        fixture = json.loads((ROOT/"results/disagreement.json").read_text())
        cuts = json.loads((ROOT/"results/thresholds.json").read_text())
        row = describe(np.array(fixture["counts_A"]), np.array(fixture["counts_B"]),fixture["tie"],
                       cuts[str(fixture["budget"])])
        for field,value in row.items():
            self.assertEqual(fixture[field],value)


if __name__ == "__main__":
    unittest.main()

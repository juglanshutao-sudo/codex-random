import csv
import json
import subprocess
import sys
import tempfile
from statistics import NormalDist
import unittest
from fractions import Fraction as F
from itertools import product
from pathlib import Path

from audit import audit
from intervals import Conditional, FiniteLaw, ranks_for, score_contains, wilson


class CoverageTests(unittest.TestCase):
    def test_quantiles_match_all_ordered_resamples(self):
        for n in (1,2,3,4):
            for x in range(n+1):
                supports = sorted(sum(i < x for i in indices)
                                  for indices in product(range(n),repeat=n))
                for level in (F(1,2),F(9,10),F(19,20)):
                    c = Conditional.build(n,x,level)
                    tail = (1-level)/2
                    def inverse(q):
                        return next(k for k in range(n+1) if
                                    F(sum(v<=k for v in supports),len(supports)) >= q)
                    self.assertEqual((c.low,c.high),(inverse(tail),inverse(1-tail)))

    def test_random_interval_distribution_by_enumerating_all_bootstrap_sets(self):
        # A mixed n=2 dataset has four equally weighted resamples, of counts 0,1,1,2.
        for b,low_index,high_index in [(1,0,0),(3,0,2),(4,0,2)]:
            level = F(1,2)
            law = FiniteLaw(Conditional.build(2,1,level),b,level)
            ordered = [sorted(outcome) for outcome in product((0,1,1,2),repeat=b)]
            expected_width = sum((v[high_index]-v[low_index])/2 for v in ordered)/len(ordered)
            self.assertAlmostEqual(law.width,expected_width)
            for p in (F(0),F(1,4),F(1,2),F(3,4),F(1)):
                hits = sum(v[low_index] <= 2*p <= v[high_index] for v in ordered)
                self.assertAlmostEqual(law.covers(p),hits/len(ordered))

    def test_score_matches_inverted_score_test(self):
        z = 1.959963984540054
        for n in (1,5,20):
            lo, hi = wilson(n,0,F(19,20))
            self.assertEqual(lo,0)
            self.assertAlmostEqual(hi,z*z/(n+z*z))
            for x in range(n+1):
                l,u = wilson(n,x,F(19,20))
                for j in range(101):
                    p = j/100
                    self.assertEqual(l<=p<=u,(x-n*p)**2 <= z*z*n*p*(1-p))

    def test_rounded_ranks_and_degeneracy(self):
        self.assertEqual(ranks_for(40,F(19,20)),(1,39))
        for n in (1,8):
            for x in (0,n):
                c = Conditional.build(n,x,F(19,20))
                law = FiniteLaw(c,40,F(19,20))
                self.assertEqual((c.low,c.high),(x,x))
                self.assertEqual(law.width,0)
                self.assertEqual(law.covers(F(1,2)),0)
                self.assertEqual(law.covers(F(x,n)),1)

    def test_rational_truth_on_opposite_sides_of_wilson_endpoint(self):
        z = F(NormalDist().inv_cdf(.975))
        endpoint = z*z/(8+z*z)
        epsilon = F(1,10**40)
        self.assertEqual(float(endpoint-epsilon),float(endpoint+epsilon))
        self.assertTrue(score_contains(8,0,endpoint,F(19,20)))
        self.assertTrue(score_contains(8,0,endpoint-epsilon,F(19,20)))
        self.assertFalse(score_contains(8,0,endpoint+epsilon,F(19,20)))

    def test_cli_hand_calibration_and_seed_replay(self):
        with tempfile.TemporaryDirectory() as temp:
            paths = [Path(temp)/name for name in ("a","b")]
            for path in paths:
                subprocess.run([sys.executable,"-B","capture.py","--n","1","2","--p",".5",
                                "--b","1","--runs","9","--out",str(path)],check=True,
                               capture_output=True)
            for f in paths[0].iterdir():
                self.assertEqual(f.read_bytes(),(paths[1]/f.name).read_bytes())
            with (paths[0]/"coverage.csv").open() as f:
                rows = {(r["n"],r["method"]):float(r["coverage"]) for r in csv.DictReader(f)}
            self.assertEqual(rows["2","ideal-bootstrap"],.5)
            self.assertEqual(rows["2","finite-bootstrap"],.25)
            self.assertEqual(rows["1","ideal-bootstrap"],0)
            self.assertEqual(json.loads((paths[0]/"settings.json").read_text())["p"],["1/2"])
            self.assertEqual(audit(paths[0]),(5,45,8))
            csv_file = paths[0]/"coverage.csv"
            with csv_file.open() as stream:
                rows = list(csv.DictReader(stream))
            next(r for r in rows if r["method"]=="finite-bootstrap")["expected_width"] = ".12345"
            with csv_file.open("w",newline="") as stream:
                writer = csv.DictWriter(stream,fieldnames=rows[0])
                writer.writeheader()
                writer.writerows(rows)
            with self.assertRaisesRegex(ValueError,"finite-B width"):
                audit(paths[0])


if __name__ == "__main__":
    unittest.main()

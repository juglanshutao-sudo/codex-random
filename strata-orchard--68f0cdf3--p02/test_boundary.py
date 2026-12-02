import csv
import itertools
import math
import statistics
import unittest
from pathlib import Path

from boundary import MASTER, checker_ratio, crossover
from orchard import theoretical_ratio
from study import paired_design

DATA = Path(__file__).parent / "evidence" / "boundary"


class BoundaryTests(unittest.TestCase):
    def test_exact_crossover(self):
        for n in (2, 3, 4, 8, 16, 64):
            threshold = crossover(n)
            self.assertAlmostEqual(theoretical_ratio(n, threshold), 1)
            self.assertLess(theoretical_ratio(n, threshold * .99), 1)
            self.assertGreater(theoretical_ratio(n, threshold + .01*(1-threshold)), 1)

    def test_checker_by_exhaustive_stratum_signs(self):
        # The first axis can be sorted by exchangeability. In an odd grid, each
        # axis has one independent fair sign for its central stratum.
        for n in (2, 3, 4, 5):
            sign_sets = []
            for center in ((-1, 1) if n % 2 else (None,)):
                signs = [-1] * (n//2)
                if center is not None:
                    signs.append(center)
                sign_sets.append(signs + [1] * (n//2))
            errors = []
            for a, b in itertools.product(sign_sets, repeat=2):
                for perm in itertools.permutations(b):
                    errors.append(sum(x*y for x, y in zip(a, perm)) / n)
            self.assertAlmostEqual(statistics.mean(errors), 0)
            self.assertAlmostEqual(n * statistics.mean(x*x for x in errors), checker_ratio(n))

    def test_raw_and_replay(self):
        with (DATA / "summary.csv").open() as f:
            summaries = list(csv.DictReader(f))
        self.assertEqual(len(summaries), 6)
        for n in (2, 3, 4):
            with (DATA / f"raw-n{n}.csv").open() as f:
                raw = list(csv.DictReader(f))
            self.assertEqual([int(r["replicate"]) for r in raw], list(range(4096)))
            for rep in (0, 177, 4095):
                for method, points in paired_design(MASTER, 2, n, rep).items():
                    positive = sum((x-.5)*(y-.5) >= 0 for x, y in points)
                    self.assertEqual(positive, int(raw[rep][method + "_same_sign"]))
                    if n == 4:
                        a = math.sqrt(6)*statistics.mean(x+y-1 for x, y in points)
                        b = 12*statistics.mean((x-.5)*(y-.5) for x, y in points)
                        self.assertAlmostEqual(a, float(raw[rep][method+"_A"]))
                        self.assertAlmostEqual(b, float(raw[rep][method+"_B"]))
            for row in (r for r in summaries if int(r["n"]) == n):
                variances = []
                for m in ("iid", "lhs"):
                    self.assertTrue(all(int(r[m+"_calls"]) == n for r in raw))
                    if row["model"] == "checker":
                        values = [1 + 2*int(r[m+"_same_sign"])/n for r in raw]
                    else:
                        s = float(row["share"])
                        values = [2 + math.sqrt(1-s)*float(r[m+"_A"]) +
                                  math.sqrt(s)*float(r[m+"_B"]) for r in raw]
                    variances.append(statistics.variance(values))
                self.assertAlmostEqual(variances[1]/variances[0], float(row["ratio"]))

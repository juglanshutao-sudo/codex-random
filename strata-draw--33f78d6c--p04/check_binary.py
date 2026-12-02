"""Regression checks for exact pilot risk, Monte Carlo receipts and binomial intervals."""
import csv
import gzip
import itertools
import math
import statistics as stats
import unittest
from fractions import Fraction
from pathlib import Path

from binary_risk import clopper_pearson, exact_states, summarize_states
from strata_draw import allocate

HERE = Path(__file__).resolve().parent


class BinaryRiskTests(unittest.TestCase):
    def test_exact_risk_against_unit_by_unit_two_wave_enumeration(self):
        groups = [(0, 1, 0, 1), (1, 1, 1, 0, 0)]
        sizes = tuple(map(len, groups))
        total, budget, pilot = sum(sizes), 7, 2
        truth = Fraction(sum(map(sum, groups)), total)
        baseline = (Fraction(1, budget) - Fraction(1, total)) * Fraction(5*4, 9*8)
        choices = [list(itertools.combinations(range(n), pilot)) for n in sizes]
        expected_risk = 0
        for picks in itertools.product(*choices):
            measured = [[g[i] for i in pick] for g, pick in zip(groups, picks)]
            residual = [[v for i, v in enumerate(g) if i not in pick] for g, pick in zip(groups, picks)]
            s = [stats.stdev(a) for a in measured]
            allocation = allocate(list(map(len, residual)), s if any(s) else [1, 1], budget - 4)
            main_options = [list(itertools.combinations(g, n)) for g, n in zip(residual, allocation)]
            estimates = [(sum(map(sum, measured)) + sum(Fraction(len(g)*sum(x), len(x))
                          for g, x in zip(residual, draws))) / total for draws in itertools.product(*main_options)]
            self.assertEqual(stats.mean(estimates), truth)
            expected_risk += stats.mean((x-truth)**2 for x in estimates) / math.prod(map(len, choices))
        exact, *_ = summarize_states(exact_states(sizes, tuple(map(sum, groups)), budget, pilot))
        self.assertEqual(exact, expected_risk/baseline)

    def test_interval_endpoints_and_published_small_sample(self):
        self.assertAlmostEqual(clopper_pearson(0, 10)[1], 1 - 0.025**0.1)
        self.assertAlmostEqual(clopper_pearson(10, 10)[0], 0.025**0.1)
        lo, hi = clopper_pearson(5, 10)
        self.assertAlmostEqual(lo, 0.1870860284473985, places=12)
        self.assertAlmostEqual(hi, 0.8129139715526015, places=12)

    def test_archived_h3_from_original_draws(self):
        misses = {48: [], 192: []}
        with gzip.open(HERE / "evidence/main/draws.csv.gz", "rt") as f:
            for row in csv.DictReader(f):
                if (row["outcome"], row["labels"], row["method"]) == ("rare", "clean", "pilot"):
                    misses[int(row["budget"])].append(int(row["pilot_events"]) == 0)
        theory = math.comb(114, 4) / math.comb(120, 4)
        with (HERE / "evidence/binary/miss_intervals.csv").open() as f:
            cases = [r for r in csv.DictReader(f) if r["labels"] == "clean"]
        self.assertEqual(len(cases), 2)
        for row in cases:
            budget = int(row["budget"])
            k, n = sum(misses[budget]), len(misses[budget])
            self.assertEqual((k, n), (959 if budget == 48 else 982, 1200))
            lo, hi = clopper_pearson(k, n)
            self.assertEqual((lo, hi), (float(row["cp_lo95"]), float(row["cp_hi95"])))
            self.assertTrue(0.75 < lo < theory < hi)
            self.assertAlmostEqual(float(row["exact_miss_probability"]), theory)

    def test_review_values_and_homogeneous_risk(self):
        # Independent V1 review results for four exact cases and the fresh binary trial stream.
        reference = {("clean",48):1.24328045, ("clean",192):0.86549632,
                     ("shuffled",48):1.81647407, ("shuffled",192):1.46516519}
        with (HERE / "evidence/binary/binary_risk.csv").open() as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 5)
        for r in rows:
            key = r["case"], int(r["budget"])
            risk = float(r["exact_adaptive_ratio"])
            if key in reference:
                self.assertAlmostEqual(risk, reference[key], places=7)
                self.assertEqual(r["mc_interval_contains_exact"], str(key != ("shuffled",48)))
            else:
                self.assertEqual(key, ("homogeneous",48))
                self.assertEqual(int(r["pilot_states"]), 625)
                self.assertAlmostEqual(float(r["mc_ratio"]), 3.038809834, places=8)
                self.assertLess(float(r["mc_lo95"]), risk)
                self.assertLess(risk, float(r["mc_hi95"]))
                self.assertTrue(float(r["exact_fixed_proportional_ratio"]) <
                                float(r["exact_paid_proportional_ratio"]) < risk)


if __name__ == "__main__":
    unittest.main(verbosity=2)

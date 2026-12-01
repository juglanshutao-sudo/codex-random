import csv
import gzip
import math
import tempfile
import unittest
from pathlib import Path

import numpy as np
from scipy.optimize import minimize_scalar
from scipy.stats import poisson

from shelf import estimate, read_rows, tail_bonus
from study import cases, run
from intervals import rate_interval
from scipy.stats import binom, binomtest


class ModelTests(unittest.TestCase):
    def test_capacity_one_closed_form(self):
        fit = estimate([(1, 1)] * 6 + [(0, 1)] * 4)
        self.assertAlmostEqual(fit["poisson_rate"], -math.log(.4), places=12)
        self.assertAlmostEqual(fit["poisson_lost_per_day"], -math.log(.4) - .6, places=12)

    def test_uninformative_and_unbounded(self):
        self.assertEqual(estimate([(0, 0)])["status"], "flat_likelihood")
        self.assertIsNone(estimate([(0, 0), (2, 2)])["poisson_rate"])
        self.assertEqual(estimate([(4, 4)])["status"], "unbounded_mle")
        self.assertEqual(estimate([(0, 2), (0, 0)])["status"], "zero_mle")

    def test_no_ties_and_zero_capacity(self):
        self.assertEqual(estimate([(1, 4), (3, 4)])["poisson_lost_per_day"], 0)
        fit = estimate([(1, 4), (3, 4), (0, 0)])
        self.assertEqual(fit["poisson_rate"], 2)
        self.assertAlmostEqual(fit["poisson_lost_per_day"], 2/3)

    def test_independent_likelihood(self):
        rows = [(0, 2), (2, 2), (9, 9), (3, 7), (0, 0)]
        def nll(rate):
            return -sum(poisson.logpmf(y, rate) if y < c else poisson.logsf(c-1, rate) for y, c in rows)
        reference = minimize_scalar(nll, bounds=(.1, 20), method="bounded")
        self.assertAlmostEqual(estimate(rows)["poisson_rate"], reference.x, places=5)

    def test_underflow_tail(self):
        self.assertEqual(poisson.sf(999, 1), 0)
        # Ratios P(1000+j)/P(1000); weighted mean excess has no underflow.
        terms = [1]
        for i in range(1, 12):
            terms.append(terms[-1] / (1000 + i))
        excess = sum(i*t for i, t in enumerate(terms)) / sum(terms)
        self.assertAlmostEqual(1 - 1000 + tail_bonus(1000, 1), excess, places=11)

    def test_observational_equivalence(self):
        cap = 5
        worlds = [[0] * 4 + [tail] * 6 for tail in (5, 500)]
        views = [[(min(d, cap), cap) for d in ds] for ds in worlds]
        self.assertEqual(views[0], views[1])
        losses = [sum(max(0, d-cap) for d in ds)/len(ds) for ds in worlds]
        self.assertEqual(losses, [0.0, 297.0])
        self.assertEqual(estimate(views[0], 500)["realized_lost_bounds_per_day"],
                         {"lower": 0, "upper": 297, "demand_ceiling": 500})
        self.assertIsNone(estimate(views[1])["realized_lost_bounds_per_day"]["upper"])
        self.assertEqual(estimate([(0, 0)], 7)["realized_lost_bounds_per_day"]["upper"], 7)
        self.assertEqual(estimate([(1, 4)])["realized_lost_bounds_per_day"]["upper"], 0)
        with self.assertRaises(ValueError):
            estimate(views[0], 4)

    def test_rate_interval(self):
        data = [(0, 0), (3, 3), (4, 9), (3, 5), (0, 4), (1, 4)]
        ci = estimate(data)["poisson_rate_interval"]
        self.assertEqual((ci["threshold"], ci["successes"], ci["trials"]), (3, 3, 5))
        independent = binomtest(3, 5).proportion_ci(.95)
        self.assertAlmostEqual(poisson.sf(2, ci["lower"]), independent.low, places=10)
        self.assertAlmostEqual(poisson.sf(2, ci["upper"]), independent.high, places=10)
        self.assertIsNone(estimate([(0, 0)])["poisson_rate_interval"]["upper"])
        self.assertIsNone(estimate([(3, 3)])["poisson_rate_interval"]["upper"])
        self.assertEqual(estimate([(0, 4)])["poisson_rate_interval"]["lower"], 0)

    def test_interval_exact_enumeration(self):
        for cap in (1, 5, 20):
            bounds = [rate_interval(cap, k, 12) for k in range(13)]
            for rate in (.1, 1, 5, 20, 40):
                probs = binom.pmf(np.arange(13), 12, poisson.sf(cap-1, rate))
                coverage = sum(p for ci, p in zip(bounds, probs)
                               if ci["lower"] <= rate and (ci["upper"] is None or rate <= ci["upper"]))
                self.assertGreaterEqual(coverage, .95 - 1e-12)

    def test_invalid_rows(self):
        for rows in ([], [(2, 1)], [(0, -1)], [(0.5, 2)], [(False, 1)], [(0, 1000001)]):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                estimate(rows)

    def test_bad_csv(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "invalid.csv"
            for content in ("stock,stock\n1,1\n", "sales,stock\n1,\n",
                            "sales,stock\n1,1,0\n", "sales,stock\n1\n"):
                path.write_text(content)
                with self.assertRaises(ValueError):
                    estimate(read_rows(path))

    def test_paired_generator(self):
        generated = list(cases(34, 150, 0))
        np.testing.assert_array_equal(generated[0][1], generated[1][1])
        _, first_d, first_c = generated[-2]
        _, last_d, last_c = generated[-1]
        np.testing.assert_array_equal(first_d, last_d)
        np.testing.assert_array_equal(sorted(first_c), sorted(last_c))
        self.assertFalse(np.array_equal(first_c, last_c))

    def test_study_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = run(tmp, 7, 1, 3)
            self.assertFalse(result["reference_settings"])
            self.assertFalse(result["primary_thresholds_met"])
            with gzip.open(Path(tmp) / "days.csv.gz", "rt") as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 18)
            self.assertTrue(all(int(r["sales"]) == min(int(r["stock"]), int(r["demand"])) for r in rows))
            with self.assertRaises(ValueError):
                run(tmp, 7, 1, 3)


if __name__ == "__main__":
    unittest.main()

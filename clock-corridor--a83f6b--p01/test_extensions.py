import unittest
from fractions import Fraction
from pathlib import Path

from clock_model import estimate
from experiment import read_trace

HERE = Path(__file__).resolve().parent

class ReviewExamples(unittest.TestCase):
    def test_shrinking_interval_can_hurt(self):
        for filename, truth, expected in (
                ("narrower.csv", 0, (-2, 1, Fraction(-1,2), 0, Fraction(-99,4))),
                ("repeated-route.csv", 7, (-23, 7, -8, 7, -43))):
            with self.subTest(filename=filename):
                rows = read_trace(HERE / "examples" / filename)
                first, all_rows = estimate(rows[:1]), estimate(rows)
                self.assertEqual(first.intersection, truth)
                self.assertLess(all_rows.upper-all_rows.lower, first.upper-first.lower)
                self.assertNotEqual(all_rows.intersection, truth)
                self.assertEqual(tuple(getattr(all_rows, key) for key in
                                       ("lower","upper","intersection","minimum_rtt","median_midpoint")),
                                 expected)

    def test_origin_and_residence_invariance(self):
        rows = [(0,-2,3,10),(20,21,29,35)]
        base = estimate(rows)
        delta = 10**80
        shift = estimate([(a,b+delta,c+delta,d) for a,b,c,d in rows])
        for key in ("lower","upper","intersection","minimum_rtt","median_midpoint"):
            self.assertEqual(getattr(shift,key)-getattr(base,key), delta)
        self.assertEqual(estimate([(a,b,c+100,d+100) for a,b,c,d in rows]), base)

class AnalyticBenchmark(unittest.TestCase):
    def test_rounded_moments_against_direct_probability_sum(self):
        from benchmark import rounded_moments
        import math
        mu = 2.0
        probabilities = [math.exp(-(k-0.5)/mu)-math.exp(-(k+0.5)/mu)
                         for k in range(1, 151)]
        expected = sum(k * p for k, p in enumerate(probabilities, 1))
        variance = sum(k*k*p for k, p in enumerate(probabilities, 1)) - expected**2
        m, v = rounded_moments(mu)
        self.assertAlmostEqual(m, expected, places=12)
        self.assertAlmostEqual(v, variance, places=12)

    def test_theoretical_floors_and_replication(self):
        from benchmark import prediction, clustered
        self.assertEqual(prediction("Q",32)["continuous_bias_us"], 93.75)
        self.assertEqual(prediction("F",128)["continuous_bias_us"], 3000)
        self.assertEqual(prediction("F",128)["continuous_width_us"], 10062.5)
        result = clustered(1001)
        self.assertEqual(result["probes"],32)
        self.assertEqual(result["independent_pairs"],4)

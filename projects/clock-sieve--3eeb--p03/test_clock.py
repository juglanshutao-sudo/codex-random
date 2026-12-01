import io
import itertools
import random
import unittest
from fractions import Fraction
from math import nan

from clock_sieve import read_pairs
from model import clock, NS, ORIGIN, OFFSET, trace, twins
from sieve import coordinates, estimate, lower_hull


class ClockTests(unittest.TestCase):
    def test_affine_reference_and_epoch_invariance(self):
        for ppm in (-288, 0, 17):
            drift = ppm*1000
            pairs = [(i*NS, 1234567 + i*(NS+drift)) for i in range(31)]
            shifted = [(s+10**21, r-10**23) for s, r in reversed(pairs)]
            for value in estimate(shifted, 7).values():
                self.assertAlmostEqual(value, ppm)
            self.assertEqual(estimate(shifted), estimate(pairs))

    def test_lp_against_enumeration(self):
        rng = random.Random(191)
        for _ in range(80):
            pts = list(enumerate(rng.randrange(40) for _ in range(9)))
            mean_x = Fraction(4)
            candidates = []
            for (x, y), (xx, yy) in itertools.combinations(pts, 2):
                k = Fraction(yy-y, xx-x)
                intercept = y-k*x
                if all(k*i+intercept <= j for i, j in pts):
                    candidates.append((k*mean_x+intercept, k))
            objective = max(v for v, k in candidates)
            optimal = [k for v, k in candidates if v == objective]
            self.assertAlmostEqual(lower_hull(pts), float((min(optimal)+max(optimal))/2))

    def test_hidden_clock_calibration(self):
        for ppm in (-40, 0, 40):
            self.assertEqual(clock(0, ppm), ORIGIN+OFFSET)
            self.assertEqual(clock(100*NS, ppm)-clock(0, ppm), 100*NS+ppm*100_000)
        self.assertEqual(trace(100, 40, "rising"), trace(100, 40, "rising"))
        self.assertNotEqual(trace(100, 40, "rising"), trace(101, 40, "rising"))

    def test_twin_bound(self):
        a, b, delays = twins()
        self.assertEqual(a, b)
        self.assertTrue(all(min(d) >= 0 for d in delays))
        for x in estimate(a).values():
            self.assertGreaterEqual(max(abs(x), abs(x-50)), 25)

    def test_input(self):
        pairs = [(i, i+7) for i in range(12)]
        for q in (-1, nan, 1.1):
            with self.assertRaises(ValueError):
                estimate(pairs, q=q)
        for points in ([], [(2, 3)], [(2, 3), (2, 4)]):
            with self.assertRaises(ValueError):
                coordinates(points)
        with self.assertRaises(ValueError):
            estimate(pairs, windows=13)
        for txt in ("x,y\n3,4", "send_ns,recv_ns\n2,", "send_ns,recv_ns\n1,2,3"):
            with self.assertRaises(ValueError):
                read_pairs(io.StringIO(txt))

if __name__ == "__main__":
    unittest.main()

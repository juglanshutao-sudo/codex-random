"""Regression cases originating in the three independent reviews of V1."""
import json
import math
import subprocess
import sys
import unittest
from fractions import Fraction
from pathlib import Path

from bearings import CUTOFF_TOL, error_deg, estimate
from membership import exact_probability, median_interval, noiseless_report, wilson

ROOT = Path(__file__).resolve().parent


def via_cli(data):
    cmd = [sys.executable, str(ROOT / 'compass.py'), 'estimate', '-']
    return json.loads(subprocess.check_output(cmd, input=json.dumps(data), text=True))


class ReviewRegression(unittest.TestCase):
    def test_exact_degree_integers_and_targets(self):
        for turns in (10**15, -(10**18), 10**400):
            a = 360 * turns + 1
            r = via_cli({'angles': [a, 1], 'unit': 'deg', 'target': a})
            for field in ('arithmetic_deg', 'reported_deg', 'target_deg'):
                self.assertAlmostEqual(r[field], 1, places=12)
            self.assertEqual(r['reported_error_deg'], 0)

    def test_extreme_radians_with_independent_constants(self):
        # Reference: mpmath 1.3.0, 450 decimal digits; mp.degrees(mp.mpf(x)) % 360.
        cases = [(1e16, 128.76798154814105), (1e20, 319.815481410517),
                 (-1e20, 40.18451858948297), (1e300, 234.87332366332632),
                 (10**26+123, 328.791397142366), (-10**320-1, 218.18559994092533)]
        for v, oracle in cases:
            with self.subTest(value=v):
                r = via_cli({'unit': 'rad', 'angles': [v], 'target': v})
                for field in ('arithmetic_deg', 'circular_deg', 'reported_deg', 'target_deg'):
                    self.assertLess(error_deg(r[field], oracle), 1e-10)
                self.assertEqual(r['reported_error_deg'], 0)

    def test_boundary_rotations_and_neighboring_directions(self):
        for t in range(360):
            base = [t] * 5 + [t+180] * 3
            r = estimate(base, 'deg')
            self.assertAlmostEqual(r['R'], .25, places=14)
            self.assertEqual(r['decision'], 'reported')
            self.assertEqual(estimate(base, 'deg', .25+4*CUTOFF_TOL)['decision'], 'below_cutoff')
            self.assertEqual(estimate(base, 'deg', .25-4*CUTOFF_TOL)['decision'], 'reported')
            # Split one same-side pair symmetrically; analytical R drops by
            # (1-cos(delta))/4. Splitting one opposite pair raises R equally.
            delta = .001
            below = [t] * 3 + [t-delta, t+delta] + [t+180] * 3
            above = [t] * 5 + [t+180, t+180-delta, t+180+delta]
            self.assertEqual(estimate(below, 'deg')['decision'], 'below_cutoff')
            self.assertEqual(estimate(above, 'deg')['decision'], 'reported')

    def test_binomial_and_interval_oracles(self):
        # Exactly the two mirror tails, K<=22 or K>=38.
        hand = Fraction(2*sum(math.comb(60, k) for k in range(23)), 2**60)
        self.assertEqual(exact_probability(60, Fraction(1, 2), 'iid'), hand)
        self.assertAlmostEqual(float(hand), .0518938959289219, places=10)
        self.assertTrue(noiseless_report(8, 5))
        self.assertFalse(noiseless_report(12, 7))
        self.assertEqual(median_interval([]), (None, None))
        self.assertEqual(median_interval([10]), (0, 180))
        self.assertEqual(median_interval(list(range(6))), (0, 5))
        self.assertAlmostEqual(wilson(0,100)[1], .0369934982069857, places=12)
        self.assertEqual(wilson(100,100)[1], 1)

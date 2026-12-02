import math
import unittest
from pathlib import Path

from model import conformal_radius, point, fit, load_rows, split

DATA = Path(__file__).resolve().parents[1] / 'data' / 'auto-mpg.data'


class CoreTests(unittest.TestCase):
    def test_corrected_rank(self):
        self.assertEqual(conformal_radius([2, 5, 1, 7], 0.8), (7, 4))
        with self.assertRaisesRegex(ValueError, 'calibration'):
            conformal_radius([1, 2, 3, 4], 0.9)
        # Decimal arithmetic avoids ceil(7.000000000000001) errors.
        self.assertEqual(conformal_radius(list(range(99)), 0.07), (6, 7))

    def test_archive_and_disjoint_splits(self):
        rows = load_rows(DATA)
        self.assertEqual(len(rows), 398)
        self.assertEqual(sum(r['horsepower'] is None for r in rows), 6)
        parts = split(rows, 554)
        self.assertEqual(len({r['id'] for group in parts.values() for r in group}), 398)
        self.assertEqual(sum(map(len, parts.values())), 398)
        self.assertTrue(all(r['model_year'] >= 1980 for r in parts['future']))
        for name in ('fit', 'calibrate', 'historical'):
            self.assertTrue(all(r['model_year'] < 1980 for r in parts[name]))

    def test_learns_a_continuous_target(self):
        rows = load_rows(DATA)
        parts = split(rows, 554)
        model = fit(parts['fit'])
        test = parts['historical']
        model_error = sum(abs(r['mpg'] - point(model, r)) for r in test)
        baseline = sum(abs(r['mpg'] - model['median_mpg']) for r in test)
        self.assertLess(model_error, 0.75 * baseline)
        self.assertTrue(all(math.isfinite(point(model, r)) for r in rows))

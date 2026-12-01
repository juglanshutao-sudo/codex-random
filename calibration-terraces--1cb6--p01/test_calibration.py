import itertools
import math
from random import Random
from statistics import fmean
import unittest
from weight_study import pooled_variances

from calibration import GRID, KNOTS, fit, interpolate, observe, pava, score, SHAPES, transfer


def reference_loss(values, weights):
    """Exhaustively enumerate monotone contiguous block fits for these small fixtures."""
    best = math.inf
    for cuts in itertools.product((False, True), repeat=len(values) - 1):
        boundaries = [0] + [i + 1 for i, cut in enumerate(cuts) if cut] + [len(values)]
        fitted = []
        for a, b in zip(boundaries, boundaries[1:]):
            level = sum(values[i] * weights[i] for i in range(a, b)) / sum(weights[a:b])
            fitted.extend([level] * (b - a))
        if all(a <= b for a, b in zip(fitted, fitted[1:])):
            best = min(best, sum(w * (obs - est)**2 for w, obs, est in zip(weights, values, fitted)))
    return best


class CoreCheck(unittest.TestCase):
    def test_exhaustive_oracle(self):
        rng = Random(144)
        for n in range(2, 9):
            for _ in range(15):
                values = [rng.uniform(-1, 1) for _ in range(n)]
                weights = [rng.uniform(.1, 10) for _ in range(n)]
                fitted = pava(values, weights)
                loss = sum(w * (obs-est)**2 for w, obs, est in zip(weights, values, fitted))
                self.assertAlmostEqual(loss, reference_loss(values, weights), places=10)
                self.assertTrue(all(a <= b for a, b in zip(fitted, fitted[1:])))

    def test_known_weighted_pool(self):
        self.assertEqual(pava([2, 0, 3], [3, 1, 1]), [1.5, 1.5, 3.0])
        self.assertEqual(pava([2, 0, 3], [1, 1, 1]), [1.0, 1.0, 3.0])

    def test_precision_ablation_uses_sigma_and_count(self):
        records = [([2, 2], 1), ([0.0], 2), ([3.0], 1)]
        result = fit(records)
        self.assertAlmostEqual(result["precision"][0], 4 / 2.25)
        self.assertEqual(result["equal"], [1.0, 1.0, 3.0])

    def test_input_checks(self):
        for values, weights in (([], []), ([1], []), ([2], [0]), ([1], [math.inf])):
            with self.assertRaises(ValueError):
                pava(values, weights)
        with self.assertRaises(ValueError):
            interpolate([0, 2], [2, 3], [-1])

    def test_design_grid_and_shift(self):
        self.assertEqual(len(GRID), 620)
        self.assertFalse(set(GRID) & set(KNOTS))
        fitted = fit(observe(0, "A"))
        pred = interpolate(KNOTS, fitted["precision"], GRID)
        self.assertEqual(score(GRID, pred, SHAPES["A"])["descending_steps"], 0)
        self.assertGreater(score(GRID, pred, SHAPES["shift"])["rmse"],
                           score(GRID, pred, SHAPES["A"])["rmse"])
        for b in SHAPES.values():
            self.assertEqual(transfer(0, b), 0)
            self.assertAlmostEqual(transfer(1, b), 1)
            self.assertEqual(transfer(fmean(b), b), transfer(b[0], b))

    def test_band_variances_center_within_knot(self):
        values = [[3, 5], [98, 102], [50, 52, 54]]
        self.assertEqual(pooled_variances(values, [0, 0, 1]), [5, 5, 4])
        with self.assertRaises(ValueError):
            pooled_variances([[42, 42]], [0])

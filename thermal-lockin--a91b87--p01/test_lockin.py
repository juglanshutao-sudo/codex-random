import math
import unittest

import numpy as np

from lockin import infer, temperature
from study import DAMPING_DEPTH, KAPPA, PERIOD, SEED, simulate


class TestLockin(unittest.TestCase):
    def test_depth_and_quarter_period(self):
        # One skin depth attenuates by e and delays the peak by P/(2π).
        times = np.array([PERIOD / (2 * math.pi), PERIOD / (2 * math.pi) + PERIOD / 4])
        np.testing.assert_allclose(temperature(times, DAMPING_DEPTH, KAPPA, PERIOD, 1., 0.),
                                   [1 / math.e, 0.], atol=1e-14)

    def test_inverse_external_phasors(self):
        # Hand-constructed readings at irregular times, independent of simulator.
        t = np.array([.03, .08, .39, .41, .52, .87])
        y = np.array([7 * np.cos(2 * math.pi * t) + 45,
                      7 / math.e * np.sin(2 * math.pi * t + math.pi / 2 - 1) - 62])
        result = infer(t, y, 1., 1.)
        for m in ("amplitude", "phase", "guided_phase"):
            self.assertAlmostEqual(result[m][0], math.pi)

    def test_rank_failure(self):
        result = simulate(KAPPA, PERIOD, 0., DAMPING_DEPTH, 4, 2, 0., 0., 18., 24., SEED, 0)[2]
        for m in ("amplitude", "phase", "guided_phase"):
            self.assertEqual(result[m], (None, "rank_deficient"))

    def test_missing_attenuation(self):
        t = np.arange(8) / 8
        y = [np.cos(2 * math.pi * t), 2 * np.cos(2 * math.pi * t - 1.)]
        result = infer(t, y, 1., 1.)
        self.assertIsNone(result["amplitude"][0])
        self.assertIsNone(result["guided_phase"][0])
        self.assertAlmostEqual(result["phase"][0], math.pi)

    def test_no_signal(self):
        t = np.arange(8) / 8
        for v, _ in infer(t, np.ones((2, 8)), 1., 1.).values():
            self.assertIsNone(v)

    def test_predeclared_wrapped_case(self):
        result = simulate(KAPPA, PERIOD, 0., 7.2 * DAMPING_DEPTH, 4, 24,
                          0., 0., 18., 24., SEED, 0)[2]
        self.assertAlmostEqual(result["phase"][0] / KAPPA, (7.2 / (7.2 - 2 * math.pi))**2)
        for m in ("amplitude", "guided_phase"):
            self.assertLess(abs(result[m][0] / KAPPA - 1), 1e-6)

    def test_reject_invalid_inputs(self):
        for y in [np.ones((2, 2)), np.full((2, 3), np.nan)]:
            with self.assertRaises(ValueError):
                infer([0., 1., 2.], y, 1., 1.)


if __name__ == "__main__":
    unittest.main()

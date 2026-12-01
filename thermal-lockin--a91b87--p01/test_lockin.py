import math
import unittest

import numpy as np

from lockin import infer, temperature
from reliability import band, precision_score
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

    def test_integer_turns_and_resolvable_neighbors(self):
        for q in [math.tau, 2 * math.tau]:
            for seed_trial in range(64):
                result = simulate(KAPPA, PERIOD, 0, q * DAMPING_DEPTH, 4, 24,
                                  0., 0., 18., 24., 123, seed_trial)[2]
                self.assertEqual(result["phase"], (None, "unresolved_phase_seam"))
                self.assertAlmostEqual(result["guided_phase"][0] / KAPPA, 1., places=7)
        for q in [math.tau - 1e-6, math.tau + 1e-6]:
            result = simulate(KAPPA, PERIOD, 0, q * DAMPING_DEPTH, 4, 24,
                              0., 0., 18., 24., 123, 0)[2]
            self.assertEqual(result["phase"][1], "ok")
            self.assertAlmostEqual(result["guided_phase"][0] / KAPPA, 1., places=7)

    def test_per_record_precision_floor(self):
        t = np.arange(96) / 24
        y = [1e12 + 8 * np.cos(math.tau*t+.25),
             8 * math.exp(-7.5) * np.cos(math.tau*t+.25-7.5)]
        result = infer(t, y, 7.5 / math.sqrt(math.pi), 1)
        self.assertLess(abs(result["amplitude"][0] - 1), 1e-5)
        self.assertLess(abs(result["guided_phase"][0] - 1), 1e-5)

    def test_weak_probe_fit_precision(self):
        t = np.arange(24) / 24
        fundamental = np.cos(math.tau * t)
        orthogonal = np.cos(2 * math.tau * t)
        y = np.array([18 + 8*fundamental + orthogonal, 24 + 2*fundamental + orthogonal])
        # Orthogonal residual sum of squares N/2. The sinusoidal diagonal of
        # (X'X)^-1 equals 2/N, leaving coefficient SE = 1/sqrt(N-3).
        self.assertAlmostEqual(precision_score(t, y, 1), 2 * math.sqrt(21))
        self.assertEqual(band(3), "middle")
        self.assertEqual(band(8), "high")
        self.assertIsNone(precision_score(t[:2], y[:, :2], 1.))

    def test_reject_invalid_inputs(self):
        for y in [np.ones((2, 2)), np.full((2, 3), np.nan)]:
            with self.assertRaises(ValueError):
                infer([0., 1., 2.], y, 1., 1.)


if __name__ == "__main__":
    unittest.main()

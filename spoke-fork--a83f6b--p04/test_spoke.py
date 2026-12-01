import unittest

import numpy as np

from spoke import fit, frequencies, fem_frequencies, properties


class SpokeTests(unittest.TestCase):
    def setUp(self):
        self.L = 0.240
        self.T = 800.0
        self.mu, self.D = properties(0.0018)
        self.modes = [1, 2, 3, 4]
        self.hz = frequencies(self.L, self.mu, self.T, self.D, self.modes)

    def test_inverse(self):
        for modes in ([1, 2], [2, 4], self.modes):
            inputs = self.hz[np.array(modes) - 1]
            tension, rigidity, residual = fit(self.L, self.mu, modes, inputs)
            self.assertAlmostEqual(tension, self.T)
            self.assertAlmostEqual(rigidity, self.D)
            self.assertLess(residual, 1e-13)

    def test_fem(self):
        freqs = fem_frequencies(self.L, self.mu, self.T, self.D, 40, 'pinned')
        np.testing.assert_allclose(freqs[:4], self.hz, rtol=0.0001)
        clamped = fem_frequencies(self.L, self.mu, self.T, self.D, 40, 'both_clamped')
        self.assertTrue(np.all(clamped > freqs))

    def test_invalid(self):
        for modes, hz in [([1, 1], [100, 200]), ([0, 1], [10, 20]),
                          ([1.5, 2], [150, 220]), ([1, 2], [10, -20]),
                          ([1, 2], [np.inf, 20]), ([1, 2], [10])]:
            with self.assertRaises(ValueError):
                fit(self.L, self.mu, modes, hz)

    def test_flexible_limit_and_negative_estimate(self):
        freqs = frequencies(self.L, self.mu, self.T, 0, self.modes)
        _, rigidity, _ = fit(self.L, self.mu, self.modes, freqs)
        self.assertAlmostEqual(rigidity, 0)
        _, rigidity, _ = fit(self.L, self.mu, [1, 2], [100, 190])
        self.assertLess(rigidity, 0)


if __name__ == '__main__':
    unittest.main()

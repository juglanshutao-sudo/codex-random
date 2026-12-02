import unittest

import numpy as np

from calibration import refit
from spoke import bounded_parameters, fit, frequencies, fem_frequencies, properties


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

    def test_bounded_identification(self):
        bounds = bounded_parameters(self.L, self.mu, self.modes, self.hz, .005)
        for name, val in [('tension_N', self.T), ('rigidity_N_m2', self.D)]:
            self.assertLess(bounds[name][0], val)
            self.assertGreater(bounds[name][1], val)
        self.assertFalse(bounds['zero_rigidity_possible'])
        small = bounded_parameters(self.L, self.mu, [1, 2], [100, 201], .005)
        self.assertTrue(small['zero_rigidity_possible'])
        mismatch = bounded_parameters(self.L, self.mu, [1, 2], [100, 190], 0)
        self.assertEqual(mismatch['status'], 'no_nonnegative_solution')
        for limit in (-.1, 1., np.nan):
            with self.assertRaises(ValueError):
                bounded_parameters(self.L, self.mu, self.modes, self.hz, limit)

    def test_exact_two_mode_boundary(self):
        for second, expected, zero in [('200.00000003', 'feasible', False),
                                      ('199.99999997', 'no_nonnegative_solution', None),
                                      ('200', 'feasible', True)]:
            with self.subTest(second=second):
                answer = bounded_parameters('.24', '.02', [1, 2], ['100', second], '0')
                self.assertEqual(answer['status'], expected)
                if expected == 'feasible':
                    self.assertEqual(answer['zero_rigidity_possible'], zero)
                    for parameter in ('tension_N', 'rigidity_N_m2'):
                        self.assertEqual(*answer[parameter])
                    self.assertEqual(answer['rigidity_N_m2'][0] == 0., zero)

    def test_three_mode_boundaries(self):
        tests = [(['99', '200', '303'], '.01', 'feasible', True),
                 (['99', '200', '303.00000000000000000000001'], '.01', 'feasible', False),
                 (['101', '200', '297'], '.01', 'feasible', True),
                 (['101', '200', '296.99999999999999999999999'], '.01', 'no_nonnegative_solution', None),
                 (['100', '200.00000003', '300.0000002'], '0', 'no_nonnegative_solution', None)]
        for values, bound, status, zero in tests:
            for modes, hz in [([1, 2, 3], values), ([3, 2, 1], values[::-1])]:
                with self.subTest(hz=hz):
                    answer = bounded_parameters('.24', '.02', modes, hz, bound)
                    self.assertEqual(answer['status'], status)
                    if status == 'feasible':
                        self.assertEqual(answer['zero_rigidity_possible'], zero)
                        for parameter in ('tension_N', 'rigidity_N_m2'):
                            self.assertLessEqual(*answer[parameter])

    def test_calibration_invariance(self):
        hz = np.vstack((self.hz, self.hz * [1.002, .999, 1.004, .997]))
        baseline = refit(self.L, self.mu, hz)
        for span, mass, clock in [(1.05, 1., 1.), (1., 1., 1.02), (.95, 1.03, .98)]:
            perturbed = refit(self.L * span, self.mu * mass, hz * clock)
            scale = [mass * span**2 * clock**2, mass * span**4 * clock**2, 1.]
            np.testing.assert_allclose(perturbed, baseline * scale, atol=1e-12)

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

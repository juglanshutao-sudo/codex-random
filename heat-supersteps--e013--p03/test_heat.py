import unittest

import numpy as np
from scipy.linalg import expm

from heat import METHODS, advance, compare, exact, initial, laplacian, rates, stages


class HeatTests(unittest.TestCase):
    def test_grid_operator_against_independent_dense_matrix(self):
        n = 16
        mat = np.diag([-2.] * n) + np.diag([1.]*(n-1), 1) + np.diag([1.]*(n-1), -1)
        mat[0, -1] = mat[-1, 0] = 1.
        mat *= n**2
        values = np.cos(np.arange(n)*1.9) + 2.
        np.testing.assert_allclose(laplacian(values), mat@values, atol=3e-13)
        np.testing.assert_allclose(exact(values, .011), expm(.011*mat)@values, atol=3e-13,
                                   rtol=0)

    def test_constant_and_checkerboard(self):
        n = 16
        np.testing.assert_allclose(laplacian(np.ones(n)), 0.)
        checker = initial(n)[1]
        np.testing.assert_allclose(laplacian(checker), -4*n*n*checker)
        at_limit = stages(n, 1, 0.)
        end, calls, _ = advance(checker[None, :], at_limit, 3)
        np.testing.assert_allclose(end[0], -checker)
        self.assertEqual(calls, 3)

    def test_chebyshev_identity_on_full_spectrum(self):
        n = 64
        for _, s, nu in METHODS[1:]:
            spectrum = rates(n)
            seq = stages(n, s, nu)
            coeffs = [0.]*s + [1.]
            p = np.polynomial.chebyshev.chebval
            expected = p((1+nu-0.5*spectrum/n**2)/(1-nu), coeffs) / p((1+nu)/(1-nu), coeffs)
            product = np.prod(1-seq[:, None]*spectrum, axis=0)
            np.testing.assert_allclose(product, expected, atol=1e-12, rtol=0)

    def test_stage_order_endpoint_and_peak(self):
        seq = stages(64, 8, .001)
        z = rates(64)
        direct = np.cumprod(1-seq[:, None]*z, axis=0)
        reverse = np.cumprod(1-seq[::-1, None]*z, axis=0)
        self.assertGreater(abs(direct).max(), 10)
        self.assertLess(abs(reverse).max(), 1.000000001)
        np.testing.assert_allclose(direct[-1], reverse[-1], atol=1e-10, rtol=0)

    def test_selection_missing_and_invalid(self):
        shared = dict(n=4, horizon="test", total=0.1, field="low", damping=0., error=0.001)
        candidates = [dict(shared, method="Euler", stages=1, cycles=10, calls=10, verified=True),
                      dict(shared, method="STS", stages=4, cycles=1, calls=4, verified=False)]
        loose, tight = compare(candidates, (0.01, 0.0001))
        self.assertEqual(loose["Euler_calls"], 10)
        self.assertIsNone(loose["STS_calls"])
        self.assertIsNone(loose["ratio"])
        self.assertIsNone(tight["Euler_calls"])


if __name__ == "__main__":
    unittest.main()

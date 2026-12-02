import math
import unittest

import numpy as np

import band_area as b


class AreaTests(unittest.TestCase):
    def test_partial_interval_and_reversed_axis(self):
        x = np.array([0., 1., 3., 7.])
        y = 2 * x + 1
        for a, v in ((x, y), (x[::-1], y[::-1])):
            self.assertAlmostEqual(b.integral(a, v, .5, 4), 19.25)

    def test_folded_duplicate_and_extrapolated_axes_rejected(self):
        for x in ([0, 1, .9, 2], [0, 1, 1, 2], [0, 1, float("nan"), 2]):
            with self.assertRaises(ValueError):
                b.integral(x, [1] * 4, 0, 2)
        with self.assertRaises(ValueError):
            b.integral([1, 2, 3], [1, 1, 1], 0, 2)

    def test_edge_peak_half_area(self):
        self.assertAlmostEqual(b.gaussian_area([(1, 800, 10)], 800, 1000),
                               10 * math.sqrt(math.pi / 2), places=10)

    def test_uniform_grid_methods_agree(self):
        x = b.grid("uniform")
        y = .2 + .01 * x + np.exp(-((x - 1200) / 22) ** 2)
        fits = b.estimates(x, y, 1e5, .01)
        np.testing.assert_allclose(fits["asls_index"], fits["asls_uniform"], atol=1e-8)

    def test_banded_asls_matches_dense_small_system(self):
        y = np.array([.2, .3, 1.1, .46, .4, .55, .49, .5])
        d = np.diff(np.eye(len(y)), 2, axis=0)
        w = np.ones(len(y))
        for _ in range(50):
            z = np.linalg.solve(np.diag(w) + 22 * d.T @ d, w * y)
            new = np.where(y > z, .06, .94)
            if np.array_equal(w, new):
                break
            w = new
        np.testing.assert_allclose(b.asls(y, 22, .06), z, rtol=1e-10)


if __name__ == "__main__":
    unittest.main()

import unittest

import numpy as np

from thermal import Grid, amplitude, scores


class ThermalChecks(unittest.TestCase):
    def test_steady_limit(self):
        self.assertAlmostEqual(amplitude(.45, 1.3, 1e9), .45/.16, places=9)

    def test_transfer_matrix_reference(self):
        # Independent two arbitrary sublayers of identical material with prescribed temperatures.
        k, c, period = .45, 1.3, 6
        m = np.sqrt(1j * 2*np.pi / (period*3600) * c*1e6/k)
        def layer(d):
            z = m*d
            return np.array([[np.cosh(z), np.sinh(z)/(k*m)],
                             [k*m*np.sinh(z), np.cosh(z)]])
        matrix = layer(.07) @ layer(.09)
        self.assertAlmostEqual(amplitude(k, c, period), abs(1/matrix[0, 1]), places=12)

    def test_duplicate_design(self):
        g = Grid(51)
        y = np.log([3, 4, 2, 3, 1, 2, 1, 3])
        p = np.full(8, 24.)
        expected = sum(((yi-g.logflux(24))/.06)**2 for yi in y)
        np.testing.assert_allclose(scores(g, p, y, .06), expected, atol=1e-10)

    def test_positive_inputs(self):
        for value in [-1, 0, float('nan'), float('inf')]:
            with self.assertRaises(ValueError):
                amplitude(value, 1, 6)


if __name__ == '__main__':
    unittest.main()

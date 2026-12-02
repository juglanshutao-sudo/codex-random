import math
import unittest

from quantized import bin_llrs, quantize


class QuantizerTests(unittest.TestCase):
    def test_integrated_awgn_likelihood(self):
        # Independent midpoint quadrature of conditional Gaussian densities.
        for sigma in (.65, .9, 1.1):
            levels = bin_llrs(sigma)
            self.assertTrue(0 < levels[0] < levels[1])
            for (low, high), llr in zip(((0, 1), (1, 14)), levels):
                width = (high - low) / 12000
                def mass(symbol):
                    return sum(math.exp(-((low + (i + .5) * width - symbol) / sigma)**2 / 2)
                               for i in range(12000))
                self.assertAlmostEqual(llr, math.log(mass(1)/mass(-1)), places=5)

    def test_bin_edges(self):
        levels = (.5, 3.)
        self.assertEqual(quantize([-1., -.001, 0., .999, 1.], levels),
                         [-3., -.5, .5, .5, 3.])

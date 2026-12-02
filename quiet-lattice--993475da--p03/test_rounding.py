"""Regression for the binary64 neighbors on either side of a quantizer threshold."""
import unittest

import numpy as np

from quiet_lattice import METHODS, quantize


class Thresholds(unittest.TestCase):
    def test_neighbors_and_saturated_rails(self):
        for boundary in (-128.5, -127.5, -0.5, 0.5, 126.5, 127.5):
            samples = np.array([np.nextafter(boundary, -np.inf), boundary,
                                np.nextafter(boundary, np.inf)])
            upper = int(boundary + 0.5)
            integers = np.array([upper - 1, upper, upper])
            for method in METHODS:
                with self.subTest(method=method, boundary=boundary):
                    codes, decoded, clipped = quantize(samples, method,
                                                       np.zeros(3), np.zeros(3))
                    np.testing.assert_array_equal(codes, integers.clip(-128, 127))
                    np.testing.assert_array_equal(decoded, codes)
                    np.testing.assert_array_equal(clipped, integers != codes)


if __name__ == "__main__":
    unittest.main()

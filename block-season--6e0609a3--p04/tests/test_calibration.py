import unittest

import numpy as np

from calibrate import expected_se_squared


class CalibrationTests(unittest.TestCase):
    def test_dense_reference(self):
        for n, length in [(4, 2), (12, 3), (16, 4)]:
            for rho in (-.6, 0., .7):
                cov = rho**np.abs(np.subtract.outer(np.arange(n), np.arange(n)))
                for method in ("moving", "fixed"):
                    stride = 1 if method == "moving" else length
                    index = range(0, n-length+1, stride)
                    blocks = np.zeros((len(index), n))
                    for row, start in enumerate(index):
                        blocks[row, start:start+length] = 1/length
                    moments = blocks @ cov @ blocks.T
                    expected = (np.diag(moments).mean()-moments.mean())/(n//length)
                    self.assertAlmostEqual(expected, expected_se_squared(n,rho,length,method))

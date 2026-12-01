import math
import unittest

import numpy as np

from allan import estimates, oadev


class AllanTests(unittest.TestCase):
    def test_constant_and_ramp(self):
        for m in (1, 2, 5, 8):
            self.assertEqual(oadev(np.ones(16), m), (0, 17-2*m))
            value, count = oadev(3*np.arange(16.)+4, m)
            self.assertAlmostEqual(value, 3*m/math.sqrt(2))
            self.assertEqual(count, 17-2*m)

    def test_exhaustive_gap_masks(self):
        y = np.array([1., -4., 0., 3., 2., -1., 5., 9.])
        for bits in range(256):
            masked = np.where([(bits >> i) & 1 for i in range(8)], y, np.nan)
            for m in range(1, 6):
                d = []
                for i in range(len(y)-2*m+1):
                    w = masked[i:i+2*m]
                    if np.isfinite(w).all():
                        d.append(w[m:].mean() - w[:m].mean())
                value, count = oadev(masked, m)
                self.assertEqual(count, len(d))
                if d:
                    self.assertAlmostEqual(value, np.sqrt(np.mean(np.square(d))/2))
                else:
                    self.assertTrue(np.isnan(value))

    def test_leading_and_interior_gaps(self):
        y = np.array([np.nan, 1., 2., np.nan, 4.])
        res = estimates(y, 1)
        self.assertEqual(res["contiguous"], oadev(np.array([1., 2.]), 1))
        self.assertEqual(res["compress"], oadev(np.array([1., 2., 4.]), 1))
        self.assertEqual(res["hold"], oadev(np.array([1., 2., 2., 4.]), 1))

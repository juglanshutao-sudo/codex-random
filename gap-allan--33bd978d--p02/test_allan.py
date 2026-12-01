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


class AuditTests(unittest.TestCase):
    def test_input_grid_and_elapsed_support(self):
        from io import StringIO
        from audit import audit_rows, read_ticks
        y = read_ticks(StringIO("tick,frequency\n10,\n11,1\n12,3\n15,2\n"))
        np.testing.assert_equal(y, [np.nan, 1., 3., np.nan, np.nan, 2.])
        rows = {r["method"]: r for r in audit_rows(y, 1, .5)}
        self.assertEqual(rows["compress"]["max_pair_elapsed_s"], 2.)
        self.assertEqual(rows["compress"]["bridged_or_held_pairs"], 1)
        self.assertEqual(rows["hold"]["bridged_or_held_pairs"], 3)
        self.assertEqual(rows["contiguous"]["genuine_pairs"], 1)

    def test_unknown_and_bad_data(self):
        from io import StringIO
        from audit import audit_rows, read_ticks
        rows = audit_rows(np.full(5, np.nan), 1, 1.)
        self.assertTrue(all(r["oadev"] == "" and r["method_pairs"] == 0 for r in rows))
        for bad in ("0,1\n0,3\n", "0,1\n1000000,3\n", "0,inf\n", "0,bad\n"):
            with self.assertRaises(ValueError):
                read_ticks(StringIO("tick,frequency\n"+bad))


class NumericalIsolationTests(unittest.TestCase):
    def test_unpaired_gate_cannot_change_later_pairs(self):
        y = np.r_[1e-5, np.nan, np.tile([0., 1e-18], 4096)]
        value, pairs = oadev(y, 1)
        self.assertEqual(pairs, 8191)
        self.assertAlmostEqual(value / (1e-18 / np.sqrt(2)), 1.0, places=12)

    def test_very_small_frequency_differences(self):
        value, pairs = oadev(np.tile([0., 1e-200], 128), 1)
        self.assertEqual(pairs, 255)
        self.assertAlmostEqual(value / (1e-200 / np.sqrt(2)), 1.0, places=12)

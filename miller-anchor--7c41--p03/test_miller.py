import math
import unittest
from miller import anchors, downward, upward, validate
import mpmath as mp


class RecurrenceTests(unittest.TestCase):
    def test_small_anchor(self):
        self.assertLess(abs(anchors(1e-8)[1] - 1e-8/3), 1e-24)
        self.assertEqual(upward(1e-8, 1, True)[1], 0)

    def test_high_order_series_oracle(self):
        # Independent power series with exact double factorial coefficient.
        with mp.workdps(100):
            for x, n in [(0.1, 2), (1., 100), (4., 120)]:
                xx = mp.mpf(x)
                term = xx**n / math.prod(range(1, 2*n+2, 2))
                value = term
                for i in range(1, 70):
                    term *= -xx**2 / (2*i*(2*n + 2*i + 1))
                    value += term
                s = downward(x, n, 40)
                self.assertLess(abs(mp.mpf(s.dual[-1])/value-1), mp.mpf('5e-14'))
                if n > 50:
                    self.assertGreater(s.rescalings, 0)

    def test_upper_boundary_and_singular_single_anchor(self):
        self.assertEqual(len(downward(2., 0, 0).dual), 1)
        # At top=1, the approximate order-zero anchor at x=3 is nonzero.
        self.assertAlmostEqual(downward(3., 1, 0).j0[0], math.sin(3)/3)
        self.assertEqual(len(upward(1., 0)), 1)

    def test_bad_inputs(self):
        for args in [(0,2,2),(math.nan,2,2),(1,-1,5),(1,4,513)]:
            with self.assertRaises(ValueError):
                validate(*args)





class DiagnosticsTests(unittest.TestCase):
    def test_forward_has_no_reverse_costs(self):
        from study import rows
        record = {r['method']: r for r in rows('manual', 1e-8, 6, 96, False)}
        for name in ('direct-seed', 'ascending'):
            self.assertEqual(record[name]['rescalings'], 0)
            self.assertIsNone(record[name]['anchor_share_j0'])
        self.assertGreater(record['miller-dual']['rescalings'], 0)
        self.assertIsNotNone(record['miller-dual']['anchor_share_j0'])

    def test_depth_is_bounded_and_calibrated(self):
        from miller import depth_report
        stable = depth_report(75., 15)
        self.assertEqual(stable['status'], 'stabilized')
        with mp.workdps(50):
            ref = mp.sqrt(mp.pi/150) * mp.besselj(mp.mpf('15.5'), 75)
            self.assertLess(abs(stable['trace'][-1]['endpoint']/ref-1), 1e-12)
        capped = depth_report(75., 15, 7)
        self.assertEqual(capped['status'], 'limit-reached')
        self.assertEqual([r['margin'] for r in capped['trace']], [0,4,7])
        self.assertTrue(all(r['confirmations'] == 0 for r in capped['trace']))
        self.assertRaises(ValueError, depth_report, 1., 1, 0, float('nan'), 1e-16)


if __name__ == '__main__':
    unittest.main()

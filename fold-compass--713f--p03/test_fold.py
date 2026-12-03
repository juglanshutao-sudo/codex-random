import tempfile
import unittest
from pathlib import Path

import numpy as np

from compass import analyze, site_rows, write_rows
from fold import GRID, bootstrap, diagnose, endpoint_comparison, profile, read_sites, rotate, simulate, vector
from spike import calibration


class FoldTest(unittest.TestCase):
    def test_analytic_anchors(self):
        report = calibration()
        self.assertLess(report['max_gold_error_deg'], 1e-10)
        self.assertLess(report['two_limb_analytic_error'], 1e-12)
        self.assertEqual(report['two_limb_peak_pct'], 65)

    def test_oblique_rotation_round_trip(self):
        v, axis = vector(313, -26), vector(225, 0)
        np.testing.assert_allclose(rotate(rotate(v, axis, 42), axis, -42), v, atol=1e-14)
        east_down = vector(90, 30)
        np.testing.assert_allclose(rotate(east_down, vector(0, 0), -30), vector(90, 0), atol=1e-14)

    def test_known_truths_and_flip(self):
        for name, target in [('post', 0), ('partial', 65), ('pre', 100)]:
            tau, *_ = profile(simulate(name, 7, rms=0))
            self.assertEqual(diagnose(tau)['peak'], target)
        p, r1, _ = profile(simulate('partial', 7))
        m, r2, _ = profile(simulate('mixed', 7))
        np.testing.assert_allclose(p, m, atol=2e-15)
        self.assertGreater(r1[85], .99)
        self.assertLess(r2[85], .08)

    def test_degenerate_and_disjoint(self):
        flat, *_ = profile(simulate('uniform', 14))
        self.assertLess(np.ptp(flat), 1e-12)
        self.assertEqual(diagnose(flat)['bands'], [(-20,120)])
        near, *_ = profile(simulate('near_axis', 14))
        self.assertEqual(diagnose(near)['status'], 'weak')
        two = np.zeros(len(GRID))
        two[[0, -1]] = 1
        self.assertEqual(diagnose(two)['bands'], [(-20,-20),(120,120)])
        self.assertIsNone(diagnose(two)['peak'])

    def test_bootstrap_replays_rows(self):
        sites = simulate('partial', 22)
        _, _, tensors = profile(sites)
        indices, reported = next(bootstrap(tensors, 1, 17))
        explicit = np.array([np.linalg.eigvalsh(a[indices].mean(axis=0))[-1] for a in tensors])
        self.assertEqual(diagnose(explicit)['peak'], reported['peak'])
        self.assertAlmostEqual(diagnose(explicit)['tau_max'], reported['tau_max'], places=14)

    def test_endpoint_ties_and_signed_effect(self):
        for case in ('post','partial','pre','uniform'):
            tau, *_ = profile(simulate(case, 51))
            expected = {'post':0,'partial':100,'pre':100,'uniform':None}[case]
            endpoint, delta = endpoint_comparison(tau)
            self.assertEqual(endpoint, expected)
            self.assertAlmostEqual(delta, float(tau[120]-tau[20]))

    def test_csv_duplicate_header_and_ragged_rows(self):
        header = 'site,dec_deg,inc_deg,strike_deg,dip_deg'
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'s.csv'
            for text, reason in [(header+',dip_deg\nX,0,0,0,45,0', 'line 1: duplicate'),
                                 (header+'\nX,0,0,0,45,0','line 2: field count'),
                                 (header+'\nX,0,0,0','line 2: field count')]:
                path.write_text(text)
                with self.assertRaisesRegex(ValueError, reason):
                    read_sites(path)

    def test_csv_roundtrip_and_bad_input(self):
        original = simulate('partial', 5)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'s.csv'
            write_rows(path, site_rows(original))
            loaded = read_sites(path)
            np.testing.assert_allclose(original.obs, loaded.obs, atol=1e-14)
            result = analyze(loaded, Path(tmp)/'result', 20, 2)
            self.assertEqual(result['resolved_draws'],20)
            path.write_text('site,dec_deg,inc_deg,strike_deg,dip_deg\nX,0,12,nan,4\n')
            with self.assertRaisesRegex(ValueError, 'line 2'):
                read_sites(path)


if __name__ == '__main__':
    unittest.main()

import unittest

import numpy as np

from pulse import GRID, diagnose, spectra, classify


class SpectrumTests(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng(801)
        self.t = np.sort(rng.uniform(0, 30, 20))
        self.y = 4 + np.sin(2*np.pi*.72*self.t + .3)

    def test_ols_matches_direct_design(self):
        freq = [0.33, 0.72, 1.91]
        actual = spectra(self.t, self.y, freq)["floating_ls"]
        for f, value in zip(freq, actual):
            theta = 2*np.pi*f*self.t
            a = np.column_stack((np.ones_like(self.t), np.cos(theta), np.sin(theta)))
            pred = a @ np.linalg.lstsq(a, self.y, rcond=None)[0]
            expected = 1 - sum((self.y - pred)**2)/sum((self.y - np.mean(self.y))**2)
            self.assertAlmostEqual(expected, value, places=11)

    def test_exact_daily_grid_is_ambiguous(self):
        t = np.array([0, 1, 3, 6, 7, 11, 15, 19, 23, 29])
        y = 5 + np.sin(2*np.pi*.72*t)
        result = diagnose(t, y)["floating_ls"]
        self.assertGreaterEqual(len(result["tied_peaks"]), 3)
        self.assertEqual(classify(result, .72, 29), "ambiguous")

    def test_jittered_noiseless_signal_and_dc_invariance(self):
        a = diagnose(self.t, self.y)
        b = diagnose(self.t + 1000, self.y + 123)
        for method in ("centered_fourier", "floating_ls"):
            self.assertEqual(a[method]["peak"], b[method]["peak"])
        self.assertAlmostEqual(a["floating_ls"]["peak"], .72)

    def test_regular_singular_frequency(self):
        t = np.arange(20.)
        y = (-1.)**t
        fp = spectra(t, y, [.5, 1.])["floating_ls"]
        np.testing.assert_allclose(fp, [1., 0.], atol=1e-12)

    def test_labels_and_validation(self):
        self.assertEqual(classify({"peak": .28, "tied_peaks": [.28]}, .72, 30), "daily_alias")
        for t, y in [([1]*8, range(8)), (range(8), [2]*8), (range(8), [np.nan]*8)]:
            with self.assertRaises(ValueError):
                spectra(t, y, GRID)


class ReviewRegressions(unittest.TestCase):
    def test_normalization_across_large_finite_and_large_dc(self):
        t = np.array([0., .4, 1.3, 1.8, 2.6, 3.9])
        y = np.array([1., -1., .5, -.25, .125, .3])
        normal = spectra(t, y)
        with np.errstate(over="raise", invalid="raise"):
            huge = spectra(t, y * 1e308)
        for method, expected in normal.items():
            np.testing.assert_allclose(huge[method], expected, atol=1e-13)
        # Adjacent representable values at a large common baseline.
        base = float(2**1000)
        ticks = np.array([0., 1., 5., 2., 3., 4.])
        close = base + np.spacing(base)*ticks
        for method in ("centered_fourier", "floating_ls"):
            np.testing.assert_allclose(spectra(t, close)[method], spectra(t, ticks)[method], atol=1e-13)

    def test_exact_semidiurnal_alias_and_nonlattice_control(self):
        from pulse import alias_relation, window_power

        n = np.arange(20)
        t = n + np.where(n % 2 == 0, .25, -.25)
        y = 5 + np.sin(2 * np.pi * .72 * t + .31)
        fit = diagnose(t, y)["floating_ls"]
        self.assertEqual(fit["tied_peaks"], [.72, 1.28])
        self.assertLess(window_power(t), 1e-25)
        self.assertAlmostEqual(window_power(t, 2.), 1.)
        relation = alias_relation(t, .72, 1.28)
        self.assertEqual(relation["relation"], "sum")
        self.assertAlmostEqual(relation["window_frequency"], 2.)
        t[0] += 1e-5
        self.assertIsNone(alias_relation(t, .72, 1.28))
        near = diagnose(t, 5 + np.sin(2 * np.pi * .72 * t + .31))["floating_ls"]
        self.assertEqual(near["tied_peaks"], [.72, 1.28])
        self.assertEqual(near["sampling_aliases"], [])
        self.assertGreater(near["runner_relative_gap"], 0.)

    def test_scan_writes_window_column_and_preserves_input(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from pulse import scan

        case = Path(__file__).parent / "examples" / "half_day_lattice.csv"
        with TemporaryDirectory(dir=Path(__file__).parent) as out:
            dest = Path(out) / "powers.csv"
            report = scan(case, dest)
            table = np.genfromtxt(dest, delimiter=",", names=True)
            self.assertEqual(len(table), len(GRID))
            self.assertEqual(report["methods"]["floating_ls"]["sampling_aliases"][0]["relation"], "sum")
            self.assertAlmostEqual(table["sampling_window_power"][GRID == 2.][0], 1.)
            self.assertLess(table["sampling_window_power"][GRID == 1.][0], 1e-25)
            with self.assertRaises(ValueError):
                scan(case, case)


if __name__ == "__main__":
    unittest.main()

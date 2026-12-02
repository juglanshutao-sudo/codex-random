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


if __name__ == "__main__":
    unittest.main()

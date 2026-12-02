import unittest

import numpy as np

from spectral import N, TONES, amplitude, magnitude, tone, window_tapers


class CalibrationTest(unittest.TestCase):
    def test_bin_center_amplitude(self):
        for window in window_tapers().values():
            self.assertAlmostEqual(amplitude(tone(40), window, 1, 40), 1.0, places=12)

    def test_rectangular_half_bin_has_dirichlet_gain(self):
        observed = amplitude(tone(40.5), window_tapers()["rect"], 1, 40.5)
        expected = 1 / (N * np.sin(np.pi / (2*N)))
        self.assertAlmostEqual(observed, expected, places=12)

    def test_dense_grid_is_interpolation_of_same_record(self):
        signal = tone(TONES + 0.375)
        for window in window_tapers().values():
            np.testing.assert_allclose(magnitude(signal, window, 16)[::16],
                                       magnitude(signal, window, 1), atol=1e-13)





class PairTest(unittest.TestCase):
    def test_high_sidelobe_fails_matched_control(self):
        from pairs import passes, read_peaks
        w = window_tapers()["rect"]
        base = 40.25
        null = read_peaks(magnitude(tone(base),w,16), 16, base, base+1.5)
        self.assertTrue(passes(null, -12, 3))

    def test_two_resolved_peaks_and_merged_counterexample(self):
        from experiment import signal_pair
        from pairs import passes, read_peaks
        pair = signal_pair(.25, 3, -12, 90)
        outputs = {}
        for name,w in window_tapers().items():
            reading = read_peaks(magnitude(pair,w,16), 16, 40.25, 43.25)
            outputs[name] = passes(reading, -12, 3)
        self.assertEqual(outputs, {"rect":True, "hann":True, "flat":False})

    def test_same_maximum_cannot_satisfy_both_peaks(self):
        from pairs import read_peaks
        self.assertIsNone(read_peaks(np.array([0,1,0]), 1, 0.5, 1.5))

    def test_direct_dft_matches_peak_band(self):
        from experiment import signal_pair
        x = signal_pair(.25,3,-12,90)
        for name,w in window_tapers().items():
            observed = magnitude(x,w,16)
            for k in (600,648,681):
                reference = abs(np.sum(x*w*np.exp(-2j*np.pi*k*np.arange(N)/(16*N))))/sum(w)
                self.assertAlmostEqual(float(observed[k]), float(reference), places=12)


if __name__ == "__main__":
    unittest.main()

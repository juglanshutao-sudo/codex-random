import unittest

import numpy as np

from decay import fft_peaks, pencil, signal, trial


class DecayTest(unittest.TestCase):
    def test_recovers_exact_noiseless_mode_parameters(self):
        t = np.arange(96) / 1000
        samples = signal(t, [177, 184], [7, 11], [0.3, 1.2])
        np.testing.assert_allclose(pencil(samples, 1000), [[177, 7], [184, 11]], atol=1e-3)

    def test_fft_refinement_of_well_separated_tones(self):
        t = np.arange(96) / 1000
        samples = signal(t, [101.35, 223.78], [0, 0], [0.4, 1.7])
        np.testing.assert_allclose(fft_peaks(samples, 1000), [101.35, 223.78], atol=0.1)

    def test_noise_realizes_target_snr_and_seed_is_repeatable(self):
        first = trial(9, (7, 11), 20, 58)
        self.assertEqual(first, trial(9, (7, 11), 20, 58))
        self.assertAlmostEqual(first["snr_db"], 20)

    def test_constant_and_incomplete_input(self):
        self.assertEqual(pencil(np.zeros(96), 1000), [])
        self.assertEqual(fft_peaks(np.zeros(96), 1000), [])
        with self.assertRaises(ValueError):
            pencil(np.zeros(3), 1000)
        with self.assertRaises(ValueError):
            fft_peaks([0, 1, np.nan, 0], 1000)


if __name__ == "__main__":
    unittest.main()

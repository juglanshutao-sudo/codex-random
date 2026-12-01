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

    def test_refinement_recovers_damping_with_fixed_true_frequencies(self):
        from decay import refine_decay

        t = np.arange(96) / 1000
        hz = [177, 184]
        samples = signal(t, hz, [7, 11], [0.3, 1.2])
        refined = refine_decay(samples, 1000, hz, [-45, 900])
        self.assertTrue(refined["converged"])
        np.testing.assert_allclose(refined["rates"], [7, 11], atol=0.001)
        self.assertLess(refined["residual_rms"], 1e-8)

    def test_report_conditions_damping_on_frequency_tolerance(self):
        from decay import summarize

        example = {"rates": [7, 11], "pencil_rates": [7, 12],
                   "fitted_decay": {"rates": [7, 11], "converged": True},
                   "within_frequency_tolerance": {"pencil": True, "hann": False, "rectangular": False}}
        outlier = dict(example, pencil_rates=[7, 111],
                       within_frequency_tolerance=dict(example["within_frequency_tolerance"], pencil=False))
        report = summarize([example, outlier])
        groups = report["damping"]
        self.assertEqual(groups["all_two_pencil_modes"]["mode_estimates"], 4)
        self.assertEqual(groups["all_two_pencil_modes"]["pencil_mae_per_s"], 25.25)
        self.assertEqual(groups["both_frequencies_within_tolerance"]["mode_estimates"], 2)
        self.assertEqual(groups["both_frequencies_within_tolerance"]["pencil_mae_per_s"], 0.5)

    def test_constant_and_incomplete_input(self):
        self.assertEqual(pencil(np.zeros(96), 1000), [])
        self.assertEqual(fft_peaks(np.zeros(96), 1000), [])
        with self.assertRaises(ValueError):
            pencil(np.zeros(3), 1000)
        with self.assertRaises(ValueError):
            fft_peaks([0, 1, np.nan, 0], 1000)


if __name__ == "__main__":
    unittest.main()

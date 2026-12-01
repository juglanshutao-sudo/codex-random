import math
import unittest

import numpy as np
from scipy.signal import resample_poly

from foldback import Converter, folded_hz, measure, tone_probe


class FoldbackTests(unittest.TestCase):
    def test_linear_decimation_samples_exactly(self):
        x = np.arange(31, dtype=float)
        np.testing.assert_array_equal(Converter(48000, 16000, "linear")(x), x[::3])

    def test_all_fractional_phases_preserve_dc_interior(self):
        for tag in ("linear", "short", "long"):
            y = Converter(44100, 16000, tag)(np.ones(1400), start=130, frames=320)
            np.testing.assert_allclose(y, 1, atol=1e-13, rtol=0)

    def test_tiny_inputs_and_left_boundary(self):
        for tag in ("linear", "long"):
            method = Converter(48000, 44100, tag)
            self.assertEqual(len(method([])), 0)
            self.assertEqual(len(method([1])), 1)
            self.assertTrue(np.isfinite(method([1])[0]))
        self.assertLess(Converter(48000, 44100, "long")([1])[0], 1)

    def test_analytic_frequency_and_noncoherent_projection(self):
        self.assertEqual(folded_hz(13000, 16000), 3000)
        self.assertEqual(folded_hz(17000, 16000), 1000)
        t = np.arange(1001) / 16000
        y = 0.37 * np.sin(2*np.pi*1210.7*t + 0.41)
        self.assertAlmostEqual(measure(y, 16000, 1210.7, 0.37)[0], 0, places=9)

    def test_shorter_kernel_and_passband_limit(self):
        self.assertLess(tone_probe(48000, 16000, 10500, .31, "long")["total_db"], -70)
        self.assertGreater(tone_probe(48000, 16000, 10500, .31, "linear")["total_db"], -.01)
        self.assertLess(tone_probe(48000, 16000, 7840, .31, "long")["tone_db"], -15)

    def test_independent_scipy_polyphase_passband(self):
        fs, ft, freq = 44100, 16000, 4000
        x = np.sin(2*np.pi*freq*np.arange(fs//4)/fs)
        y = Converter(fs, ft, "long")(x)
        external = resample_poly(x, 160, 441)
        self.assertLess(np.max(np.abs(y[100:-100] - external[100:-100])), .003)

    def test_large_equivalent_initial_phases(self):
        for phase in (1e18, -1e18, 1e300):
            wrapped = math.atan2(math.sin(phase), math.cos(phase))
            for method in ("linear", "short", "long"):
                raw = tone_probe(48000, 16000, 440, phase, method)
                reference = tone_probe(48000, 16000, 440, wrapped, method)
                for metric in ("tone_db", "total_db"):
                    self.assertAlmostEqual(raw[metric], reference[metric], places=10)

    def test_reject_unmeasurable_or_unbounded_inputs(self):
        for args in ((48000,0,1000), (16000,48000,1000), (48000,16000,24000),
                     (48000,16000,8000), (48000,16000,16000), (48000,16000,math.nan)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                tone_probe(*args, .31, "long")


if __name__ == "__main__":
    unittest.main()

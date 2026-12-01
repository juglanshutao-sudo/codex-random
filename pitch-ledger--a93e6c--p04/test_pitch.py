"""Contracts independent of the benchmark's generated scoring table."""
import math
import unittest

import numpy as np

from estimators import estimate, curves, FRAME
from study import classify
from signals import cases, synthesize, RATE


class PitchTests(unittest.TestCase):
    def test_analytic_period(self):
        # 64 samples per period puts the fundamental precisely on the lag grid.
        frame = 0.5 * np.sin(2 * np.pi * np.arange(FRAME) / 64)
        result = estimate(frame, RATE)
        self.assertLess(abs(result["yin"].hz - 250), 0.2)

    def test_periodic_control_has_true_doubled_pitch(self):
        specimen = next(c for c in cases() if c.kind == "even_only")
        self.assertEqual(specimen.reference, 2 * specimen.nominal)
        sample, _ = synthesize(specimen, 8401)
        start = (len(sample) - FRAME) // 2
        self.assertLess(abs(1200 * math.log2(
            estimate(sample[start:start + FRAME] / 32768, RATE)["yin"].hz / specimen.reference)), 10)

    def test_unvoiced_silence_and_dc(self):
        for level in (0.0, 0.1):
            for reading in estimate(np.full(FRAME, level), RATE).values():
                self.assertIsNone(reading.hz)

    def test_score_bins_and_denominators(self):
        for estimate_hz, expected in [(None, "miss"), (220, "correct"), (440, "octave_up"),
                                      (110, "octave_down"), (660, "other_pitch")]:
            self.assertEqual(classify(220, estimate_hz)[0], expected)
        self.assertEqual(classify(None, None)[0], "correct_unvoiced")
        self.assertEqual(classify(None, 220)[0], "false_alarm")
        self.assertEqual(classify(220, 220 * 2**(49.999 / 1200))[0], "correct")
        self.assertEqual(classify(220, 220 * 2**(50.001 / 1200))[0], "other_pitch")

    def test_inclusive_bin_endpoints(self):
        for midpoint, label in [(0, "correct"), (-1200, "octave_down"), (1200, "octave_up")]:
            for direction in (-1, 1):
                for offset, expected in [(50, label), (50.000001, "other_pitch")]:
                    hz = 196 * 2**((midpoint + offset * direction) / 1200)
                    self.assertEqual(classify(196, hz)[0], expected)

    def test_search_limits_on_quantized_sinusoids(self):
        t = np.arange(FRAME) / RATE
        for hz in (60, 999, 1000):
            for phase in np.arange(16) * (2 * np.pi / 16):
                wave = np.rint(24000 * np.sin(2*np.pi*hz*t + phase)) / 32768
                values = estimate(wave, RATE)
                self.assertEqual(classify(hz, values["yin"].hz)[0], "correct")
                if hz == 60:
                    self.assertEqual(classify(hz, values["acf"].hz)[0], "correct")
                for reading in values.values():
                    if reading.hz is not None:
                        self.assertLessEqual(60, reading.hz)
                        self.assertLessEqual(reading.hz, 1000)

    def test_both_peak_priorities_on_identical_pcm(self):
        for kind, old, new in [("harmonic", "other_pitch", "correct"),
                               ("weak_odd", "other_pitch", "octave_up")]:
            c = next(c for c in cases() if c.kind == kind and c.nominal == 196 and c.rep == 0)
            pcm, _ = synthesize(c, 8401)
            start = (len(pcm) - FRAME) // 2
            r = estimate(pcm[start:start + FRAME] / 32768, RATE)
            self.assertEqual(classify(c.reference, r["acf"].hz)[0], old)
            self.assertEqual(classify(c.reference, r["acf_early"].hz)[0], new)

    def test_curve_against_direct_time_domain(self):
        x = np.random.default_rng(72).normal(size=FRAME)
        cmnd, rho = curves(x, 269)
        a = x - x.mean()
        width = FRAME - 269
        for k in (16, 73, 201, 268):
            l, r = a[:width], a[k:k+width]
            differences = [np.sum((l - a[j:j+width])**2) for j in range(1, k+1)]
            self.assertAlmostEqual(cmnd[k], differences[-1] / np.mean(differences), places=10)
            self.assertAlmostEqual(rho[k], np.dot(l, r) / np.linalg.norm(l) / np.linalg.norm(r), places=10)

    def test_matched_noise_and_quantization(self):
        subset = [c for c in cases() if c.nominal == 196 and c.rep == 0 and c.snr is not None]
        self.assertEqual(len(subset), 4)
        for case in subset:
            samples, achieved = synthesize(case, 8401)
            self.assertAlmostEqual(case.snr, achieved, places=9)
            self.assertEqual(samples.dtype, np.dtype("<i2"))
            self.assertLess(np.abs(samples.astype(float)).max(), 32767)


if __name__ == "__main__":
    unittest.main()

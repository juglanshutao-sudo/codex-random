import unittest
import numpy as np
from quietrail import FS, HIGH, LOW, N, quantize, spectrum, stimulus, tpdf


class KernelChecks(unittest.TestCase):
    def test_signed_ties_clamps_and_peak(self):
        x = np.array([LOW-1, LOW, -1.5, -0.5, 0.5, 1.5, HIGH, HIGH+1])
        codes, lo, hi, first, last = quantize(x, np.zeros_like(x), False)
        np.testing.assert_array_equal(codes, [LOW, LOW, -1, 0, 1, 2, HIGH, HIGH])
        self.assertEqual((lo, hi, first, last), (1, 1, LOW-1, HIGH+1))

    def test_two_periods_of_idle_cycle(self):
        x = np.full(64, 1/32)
        codes, *_ = quantize(x, np.zeros(64), True)
        self.assertEqual(np.flatnonzero(codes).tolist(), [15, 47])
        self.assertEqual(sum(codes), 2)

    def test_feedback_includes_dither(self):
        x = np.zeros(4)
        codes, *_ = quantize(x, [0.75, 0, 0, 0], True)
        np.testing.assert_array_equal(codes, [1, -1, 0, 0])

    def test_spectrum_endpoints_and_odd_lengths(self):
        for n in [15, 16, N]:
            x = (-1.0) ** np.arange(n) + 0.5
            hz, p = spectrum(x)
            self.assertAlmostEqual(p.sum(), np.mean(x*x))
            if n % 2 == 0:
                self.assertEqual(hz[-1], FS / 2)
                self.assertAlmostEqual(p[0], 0.25)
                self.assertAlmostEqual(p[-1], 1)

    def test_coherent_sine_and_white_dither_scale(self):
        _, p = spectrum(stimulus("quiet_sine"))
        self.assertEqual(np.argmax(p), 337)
        self.assertAlmostEqual(p[337], 0.75**2 / 2)
        d = tpdf(100, N)
        np.testing.assert_array_equal(d, tpdf(100, N))
        self.assertLess(np.max(np.abs(d)), 1)
        self.assertAlmostEqual(d.var(), 1/6, delta=0.01)

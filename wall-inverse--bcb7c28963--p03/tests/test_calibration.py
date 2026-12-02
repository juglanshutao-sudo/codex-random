import unittest

import numpy as np

from robustness import log_gradient, profile_gain
from thermal import log_amplitude


class CalibrationTests(unittest.TestCase):
    def test_closed_form_gradient_matches_central_differences(self):
        expected = []
        truth = np.array([.62, 1.15])
        h = 1e-5
        for i in (0, 1):
            step = np.zeros(2)
            step[i] = h
            expected.append((log_amplitude(*(truth*np.exp(step)), 6) -
                             log_amplitude(*(truth*np.exp(-step)), 6)) / (2*h))
        np.testing.assert_allclose(log_gradient(*truth, 6), expected, rtol=1e-8)

    def test_free_gain_exactly_removes_common_offset(self):
        residual = np.array([.27, .31, .29])
        gain, score = profile_gain(residual, .06)
        self.assertAlmostEqual(gain, residual.mean())
        gain2, score2 = profile_gain(residual+1.7, .06)
        self.assertAlmostEqual(gain2-gain, 1.7)
        self.assertAlmostEqual(score2, score)

    def test_reference_reading_pulls_gain_toward_it(self):
        residual = np.array([.2, .2])
        inferred, score = profile_gain(residual, .06, calibration=.05, calibration_sigma=.03)
        self.assertAlmostEqual(inferred,.1)
        self.assertGreater(score,0)

import math
import unittest
from phase_study import matched_pair, sample_clock


class SamplingPhaseTests(unittest.TestCase):
    def test_misaligned_clock_brackets_mask(self):
        times = sample_clock(4, 0.5)
        visible = [t for t in times if not 20 < t < 52]
        self.assertEqual(max(t for t in visible if t<=20), 18)
        self.assertEqual(min(t for t in visible if t>=52), 54)
        self.assertEqual((visible[0], visible[-1]), (0, 120))

    def test_hidden_peak_uses_same_thermal_model(self):
        pair = matched_pair()
        self.assertAlmostEqual(pair['visible_after_C'], 5)
        up = 8*math.log(7/4)
        down = 20+8*math.log((pair['peak_C']-pair['cold_C'])/(8-pair['cold_C']))
        self.assertAlmostEqual(pair['pulse_min'], down-up)
        self.assertAlmostEqual(pair['minimax_lower_min'], (down-up)/2)

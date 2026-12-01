from fractions import Fraction
import unittest
from gap_sweep import compare_frame


class GapSensitivityTest(unittest.TestCase):
    def test_terminal_island_has_negative_bias_and_only_eight_in_sixty_cover(self):
        result = compare_frame([*range(1, 60), 100], 8, 100)
        self.assertEqual(result["corrected_bias"], -34)
        self.assertEqual(result["coverage"], Fraction(8, 60))

    def test_complete_frame_reproduces_known_variance(self):
        for k in (2, 8, 20, 100):
            row = compare_frame(range(1, 101), k, 100)
            self.assertEqual(row["corrected_mse"], Fraction(101 * (100-k), k*(k+2)))
            self.assertEqual(row["corrected_bias"], 0)

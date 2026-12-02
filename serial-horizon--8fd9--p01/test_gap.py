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

    def test_all_saved_gap_positions_using_cdf_differences(self):
        import csv
        from functools import cache
        from math import comb
        from pathlib import Path

        @cache
        def linear_upper(m):
            u = m
            while 20 * comb(m, 8) > comb(u + 1, 8):
                u += 1
            return u

        path = Path(__file__).parent / "evidence/gap-placement.csv"
        with path.open() as f:
            rows = list(csv.DictReader(f))
        self.assertEqual([int(r["first_missing"]) for r in rows], list(range(1, 61)))
        for start, row in enumerate(rows, 1):
            labels = list(range(1, start)) + list(range(start + 40, 101))
            expected = dict.fromkeys(("max_bias", "max_mse", "corrected_bias", "corrected_mse",
                                      "coverage", "mean_width"), 0)
            previous = 0
            for m in range(1, 101):
                cumulative = comb(sum(x <= m for x in labels), 8)
                weight, previous = cumulative - previous, cumulative
                if weight:
                    err = Fraction(9 * m, 8) - 101
                    u = linear_upper(m)
                    values = (m - 100, (m - 100)**2, err, err**2, u >= 100, u - m)
                    for field, value in zip(expected, values):
                        expected[field] += weight * value
            for field in expected:
                self.assertEqual(Fraction(expected[field], previous), Fraction(row[field]))

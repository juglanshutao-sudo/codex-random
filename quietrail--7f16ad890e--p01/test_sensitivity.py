from fractions import Fraction
import unittest
from unittest.mock import patch

from sensitivity import comb_probe, white_clip_probability


class SensitivityChecks(unittest.TestCase):
    def test_triangular_tail(self):
        self.assertEqual(white_clip_probability(0), 1 / 8)
        self.assertEqual(white_clip_probability(1 / 8), 9 / 128)
        self.assertEqual(white_clip_probability(1 / 2), 0)
        self.assertEqual(white_clip_probability(5), 0)
        with self.assertRaises(ValueError):
            white_clip_probability(-0.1)

    @patch("sensitivity.SEEDS", (100,))
    def test_moving_line_and_exact_comb_energy(self):
        for q in (8, 16, 32, 64):
            row = next(comb_probe(Fraction(1, q), 2048))
            self.assertAlmostEqual(row["ef_comb_lsb2"], (q-1)/q**2)
            self.assertLess(row["ef_outside_comb_lsb2"], 1e-28)
            self.assertEqual(row["ef_1500hz_lsb2"] > 0, q >= 32)

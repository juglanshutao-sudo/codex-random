import unittest
from fractions import Fraction
import numpy as np
from exact_null import score_masses, rejection_rates
from spacings import exact_histogram


class ExactCalibration(unittest.TestCase):
    def test_occupancy_is_independent_oracle(self):
        for n in range(2, 7):
            for k in range(2, 8):
                self.assertEqual(score_masses(n, k), exact_histogram(n, k))

    def test_uniform_tie_ranks(self):
        rates = rejection_rates({4: 100}, np.full(19, 4))
        self.assertEqual(rates, (0, Fraction(1, 20)))

    def test_resolution_limit(self):
        with self.assertRaises(ValueError):
            score_masses(96, 25)

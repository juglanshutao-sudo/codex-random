"""Numeric boundary of third-party SCORE comparisons; no browser dependency."""
import unittest
from decimal import Decimal

from tools import player_check


class PlayerScores(unittest.TestCase):
    def test_reported_browser_roundoff(self):
        for expected, observed, error in [('0.3', '0.30000000000000004', '4e-17'),
                                          ('0.05', '0.050000000000000044', '4.4e-17'),
                                          ('0.8', '0.7999999999999999', '1e-16')]:
            with self.subTest(observed=observed):
                self.assertEqual(player_check.compare_score(expected, observed), (Decimal(error), True))

    def test_absolute_threshold_and_smallest_scoring_increment(self):
        for observed, passed in [('1e-13', True), ('-1e-13', True), ('1.0001e-13', False),
                                 ('-1.0001e-13', False), ('1e-9', False)]:
            with self.subTest(observed=observed):
                self.assertEqual(player_check.compare_score('0', observed), (abs(Decimal(observed)), passed))

    def test_nonfinite_and_absent_scores_fail(self):
        for observed in [None, 'NaN', 'Infinity', '-Infinity', 'invalid']:
            with self.subTest(observed=observed):
                self.assertEqual(player_check.compare_score('0', observed), (None, False))

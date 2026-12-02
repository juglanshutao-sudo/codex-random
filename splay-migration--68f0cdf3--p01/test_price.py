import csv
import gzip
import math
import unittest
from collections import Counter
from fractions import Fraction
from pathlib import Path

from price_frontier import analyze


class PriceFrontierTests(unittest.TestCase):
    def test_archived_general_tree_runs(self):
        archive = Path(__file__).parent / 'evidence' / 'all-orders.csv.gz'
        with gzip.open(archive, 'rt') as rows:
            expected = Counter(int(r['rotations']) for r in csv.DictReader(rows))
        result = analyze((4, 4, 4), Fraction(5, 3))
        self.assertEqual({r['rotations']: r['orders'] for r in result['histogram']}, expected)
        self.assertEqual(result['verdicts'], {'win': 0, 'tie': 10, 'loss': 34640})

    def test_degenerate_and_asymmetric_histograms(self):
        self.assertEqual(analyze((0, 11, 0), Fraction(100))['verdicts']['tie'], 1)
        self.assertEqual(analyze((0, 0, 0), Fraction(0))['verdicts']['tie'], 1)
        result = analyze((2, 3, 4), Fraction(1, 7))
        self.assertEqual(result['orders'], math.factorial(9) // (2 * 6 * 24))

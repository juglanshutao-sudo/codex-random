import subprocess
import sys
import unittest
from fractions import Fraction

class MomentCase(unittest.TestCase):
    def test_third_draw_formula_separates_twins(self):
        for weights, expected in [('4,4,1', '32/243'), ('5,2,2', '40/243')]:
            report = subprocess.check_output([sys.executable, 'collision.py', 'moments', '--weights', weights], text=True)
            fields = dict(line.split(' = ') for line in report.splitlines())
            self.assertEqual(Fraction(fields['q2']), Fraction(11, 27))
            self.assertEqual(Fraction(fields['survival at draw 3']), Fraction(expected))

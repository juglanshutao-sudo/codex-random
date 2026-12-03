import unittest
from fractions import Fraction
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scope_check import study


class ReviewCases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = list(study())

    def test_nonendpoint_tie_with_different_laws(self):
        for q in (Fraction(1, 16), Fraction(15, 16)):
            group = [r for r in self.rows if r[0] == "registered" and r[2] == q]
            self.assertEqual({r[4] for r in group}, {"2,2,2"})
            self.assertEqual({r[7] for r in group}, {Fraction(181643972669, 330712481792)})
            self.assertEqual({r[8] for r in group}, {0})
            self.assertTrue(all(r[9] > 0 for r in group))

    def test_alternate_start_reversals(self):
        delta = {(r[0], r[2]): r[8] for r in self.rows}
        for q in (Fraction(1, 4), Fraction(3, 4)):
            self.assertEqual(delta["alternating", q], Fraction(4718459, 20185088))
        self.assertEqual(delta["alternating", Fraction(1, 2)], Fraction(1115,7392))
        self.assertEqual(delta["six_card", Fraction(1, 2)], Fraction(19,960))

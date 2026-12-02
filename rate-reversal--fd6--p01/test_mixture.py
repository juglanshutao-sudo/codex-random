import unittest
from fractions import Fraction as F
from io import StringIO

from mixture import target_mixture
from rates import Cell, Row


class TargetMixtureTests(unittest.TestCase):
    def test_missing_rate_creates_interval_of_abstention(self):
        rows = [Row("x", F(1), Cell(0, 0), Cell(1, 2)),
                Row("y", F(0), Cell(1, 1), Cell(0, 1))]
        result = target_mixture(rows, StringIO("stratum,weight\ny,10\nx,0\n"))
        self.assertEqual(result["breakpoints"], [F(0), F(1,3), F(1)])
        self.assertEqual([r["sign"] for r in result["open_segments"]], ["abstain","positive"])
        self.assertEqual(result["at_breakpoints"][1]["sign"], "abstain")

    def test_exact_zero_transition_is_a_separate_point(self):
        rows = [Row("x", F(3), Cell(0,1), Cell(1,1)), Row("y", F(0), Cell(1,1), Cell(0,1))]
        result = target_mixture(rows, StringIO("stratum,weight\nx,0\ny,5\n"))
        self.assertEqual([r["sign"] for r in result["at_breakpoints"]], ["negative","zero","positive"])
        self.assertEqual([r["sign"] for r in result["open_segments"]], ["negative","positive"])

    def test_reference_must_cover_exactly_the_same_strata(self):
        rows = [Row("x", F(1), Cell(1,1), Cell(1,1))]
        for invalid in ("x,0", "missing,2", "x,1\nx,1","x,1/0","x,-1"):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                target_mixture(rows, StringIO("stratum,weight\n"+invalid+"\n"))

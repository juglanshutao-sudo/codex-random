import unittest
from orbit import run
from tag import Cursor


class BoundaryLabels(unittest.TestCase):
    def test_last_rows_explain_each_outcome(self):
        cases = [
            ("1", [""], 2, 2, "[halt: empty queue]"),
            ("1", ["1"], 2, 2, "[repeat: same state as t=0]"),
            ("11", [""], 1, 2, "[step_limit: 1/1 steps used; unknown]"),
            ("1", ["11"], 7, 2, "[cell_limit: next queue needs 3 bits, cap 2; unknown]"),
        ]
        for initial, program, steps, cells, label in cases:
            with self.subTest(label=label):
                c = Cursor(run({"initial": initial, "program": program}, steps, cells))
                c.go(c.end)
                self.assertIn(label, c.row())
                self.assertNotIn(" append=", c.row())

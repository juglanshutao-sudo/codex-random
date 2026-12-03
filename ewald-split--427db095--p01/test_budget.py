import math
import unittest
from decimal import Decimal

from bounds import tail_bounds
from budget import choices, recommend


class BudgetTests(unittest.TestCase):
    def test_closed_ball_and_tail_envelopes(self):
        # The exact binary64 value of sqrt(3) lies slightly below the shell.
        root = math.sqrt(3)
        for b in (.5, 1.3, 3):
            none = tail_bounds(b, 0, 0)
            below = tail_bounds(b, root, root)
            above = tail_bounds(b, math.nextafter(root, math.inf), math.nextafter(root, math.inf))
            full = tail_bounds(b, 24, 24)
            self.assertEqual(none[1], below[1])
            for i in (0, 1, 2):
                self.assertGreater(below[i], above[i])
                self.assertGreater(above[i], full[i])
                self.assertGreater(full[i], 0)

    def test_budget_selection(self):
        rows = list(choices())
        self.assertEqual(len(rows), 900)
        text = recommend(rows, 300, Decimal("1e-8"))
        self.assertIn("Least-cost configuration meeting tolerance: b=1.4 R=3 K=3.5 terms=300", text)
        self.assertIn("No grid configuration meets", recommend(rows, 100, Decimal("1e-8")))
        self.assertIn("No configuration fits", recommend(rows, 11, Decimal(1)))


if __name__ == "__main__":
    unittest.main()

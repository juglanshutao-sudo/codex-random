import random
import unittest

from exact import enumerate_moments, reference
from experiment import Attempt, Block, blind, growth, lower_bound, reduction, stream


class Script:
    def __init__(self, directions):
        self.directions = iter(directions)

    def choice(self, allowed):
        selected = next(self.directions)
        if selected not in allowed:
            raise ValueError(f"illegal replay: {selected} outside {allowed}")
        return selected


class WalkTest(unittest.TestCase):
    def test_exact_counts_and_four_step_moments(self):
        counts, seconds = enumerate_moments()
        self.assertEqual(counts, [reference()[n] for n in range(15)])
        # Four-step growth has weight 72 with probability 2/9, else 108.
        self.assertEqual(seconds[4], (2*72**2+7*108**2)//9)
        self.assertEqual(seconds[3], 36**2)

    def test_exact_variance_order_and_six_step_growth(self):
        counts, seconds = enumerate_moments()
        for n in range(4):
            self.assertEqual(seconds[n], counts[n]**2)
        for n in range(4, 15):
            self.assertLess(seconds[n], counts[n]*4*3**(n-1))
        self.assertEqual(seconds[6]-counts[6]**2, 43488)

    def test_arrive_at_closed_tip(self):
        corner = [1, 1j, 1j, -1, -1, -1j, 1]
        completed = growth(7, Script(corner))
        self.assertEqual(completed.accepted_steps, 7)
        self.assertGreater(completed.weight, 0)
        self.assertEqual(completed.outcome, "success")
        self.assertEqual(growth(8, Script(corner)), Attempt(0, 7, "trap"))

    def test_square_collision(self):
        self.assertEqual(blind(4, Script([1, 1j, -1, -1j])), Attempt(0, 3, "collision"))
        with self.assertRaisesRegex(ValueError, "illegal replay"):
            blind(2, Script([1, -1]))

    def test_no_error_short(self):
        for sampler in (blind, growth):
            for n, weight in ((0, 1), (1, 4), (2, 12), (3, 36)):
                self.assertEqual(sampler(n, random.Random(9)), Attempt(weight, n, "success"))

    def test_stream_and_undefined_ratios(self):
        a = stream(7, 14, "growth", 2).random()
        self.assertEqual(a, stream(7, 14, "growth", 2).random())
        self.assertNotEqual(a, stream(7, 14, "blind", 2).random())
        constant = [Block(2, 8, 32, 0)] * 2
        self.assertIsNone(reduction(constant, constant))
        self.assertIsNone(lower_bound(constant, constant, random.Random(3)))


if __name__ == "__main__":
    unittest.main()

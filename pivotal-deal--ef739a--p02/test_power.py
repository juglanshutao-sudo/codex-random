"""Independent exhaustive oracle uses only indexed prefix sums and permutations."""
import unittest
from fractions import Fraction
from itertools import accumulate, permutations
from math import factorial

from power import GAMES, METHODS, exact, sample


class VotingTest(unittest.TestCase):
    def test_exhaustive_oracle(self):
        for weights, _ in GAMES.values():
            for q in range(1, sum(weights) + 1):
                n = len(weights)
                winners, doubles = [0] * n, [0] * n
                for order in permutations(range(n)):
                    totals = list(accumulate(weights[j] for j in order))
                    i = order[next(k for k, w in enumerate(totals) if w >= q)]
                    # In forward order the reverse pivot crosses the dual quota.
                    j = order[next(k for k, w in enumerate(totals) if w > sum(weights) - q)]
                    winners[i] += 1
                    doubles[i] += i == j
                truth = exact(weights, q)
                self.assertEqual(truth.power, tuple(Fraction(x, factorial(n)) for x in winners))
                self.assertEqual(truth.both, tuple(Fraction(x, factorial(n)) for x in doubles))

    def test_protocol(self):
        for name, ratio in (("center", 2), ("edge", Fraction(3, 4))):
            a, b = exact(*GAMES[name]).risks(32)
            self.assertEqual(b / a, ratio)
        self.assertEqual(exact(*GAMES["dominant"]).risks(32), (0, 0))
        self.assertEqual(exact((1,), 1).power, (1,))

    def test_samples(self):
        for method in METHODS:
            counts = sample(*GAMES["dummy"], method, 128, 12)
            self.assertEqual(sum(counts), 128)
            self.assertEqual(counts[-1], 0)
            self.assertEqual(sample(*GAMES["dummy"], method, 128, 12), counts)

    def test_invalid_inputs(self):
        for weights, quota in [((), 1), ((-2, 5), 2), ((1, 2), 0), ((0, 0), 1)]:
            with self.assertRaises(ValueError):
                exact(weights, quota)
        with self.assertRaises(ValueError):
            sample((1, 1), 2, "reverse", 3, 4)


if __name__ == "__main__":
    unittest.main()

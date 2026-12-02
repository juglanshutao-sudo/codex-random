"""Independent exhaustive oracle uses only indexed prefix sums and permutations."""
import unittest
from fractions import Fraction
from itertools import accumulate, permutations
from math import factorial

from power import GAMES, METHODS, QuotaProfile, exact, sample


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

    def test_profile_agrees_at_all_quotas(self):
        for weights, _ in GAMES.values():
            profile = QuotaProfile(weights)
            for quota in range(1, sum(weights) + 1):
                self.assertEqual(exact(weights, quota), profile.at(quota))
                self.assertEqual(profile.at(quota), profile.at(sum(weights) + 1 - quota))

    def test_individual_and_total_effect(self):
        truth = exact(*GAMES["mixed"])
        self.assertEqual(truth.covariance()[0], Fraction(3, 20))
        self.assertEqual(truth.covariance()[-1], Fraction(-1, 144))
        a, b = truth.risks(128)
        self.assertEqual(sum(truth.covariance()), 128 * (b - a))

    def test_large_symmetric_and_scaled_games(self):
        for n in (17, 20, 21, 128):
            weights = [10**20] * n
            truth = exact(weights, (n // 2) * 10**20 + 1)
            self.assertEqual(truth.power, (Fraction(1, n),) * n)
            self.assertEqual(truth.both, truth.power if n % 2 else (0,) * n)
        dummy = QuotaProfile((10, 0, 0))
        for q in (1, 5, 10):
            self.assertEqual(dummy.at(q).risks(128), (0, 0))

    def test_profile_limits(self):
        with self.assertRaisesRegex(ValueError, "exceeds limit"):
            QuotaProfile([1] * 129)
        with self.assertRaisesRegex(ValueError, "exceeds limit"):
            QuotaProfile([1] * 19 + [10**8])
        profile = QuotaProfile((5, 3, 2, 1))
        for invalid in (0, 12, True):
            with self.assertRaises(ValueError):
                profile.at(invalid)

    def test_invalid_inputs(self):
        for weights, quota in [((), 1), ((-2, 5), 2), ((1, 2), 0), ((0, 0), 1)]:
            with self.assertRaises(ValueError):
                exact(weights, quota)
        with self.assertRaises(ValueError):
            sample((1, 1), 2, "reverse", 3, 4)


if __name__ == "__main__":
    unittest.main()

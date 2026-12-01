import itertools
import unittest
from fractions import Fraction

from step_budget import solve


def direct_sse(values, ends):
    start = 0
    cost = Fraction()
    for end in ends:
        chunk = values[start:end]
        mean = Fraction(sum(chunk), len(chunk))
        cost += sum((v - mean) ** 2 for v in chunk)
        start = end
    return cost


class SegmentationTests(unittest.TestCase):
    def test_ramp_counterexample(self):
        exact = solve([1, 2, 3, 4, 5, 6], 3, 'exact')
        greedy = solve([1, 2, 3, 4, 5, 6], 3, 'greedy')
        self.assertEqual(exact.ends, (2, 4, 6))
        self.assertEqual(exact.sse, Fraction(3, 2))
        self.assertEqual(greedy.sse, Fraction(5, 2))

    def test_exhaustive_oracle(self):
        cases = 0
        for n in range(1, 7):
            for values in itertools.product([0, 1], repeat=n):
                for k in range(1, n + 1):
                    cuts = itertools.combinations(range(1, n), k - 1)
                    minimum = min(direct_sse(values, (*c, n)) for c in cuts)
                    for method in ('exact', 'greedy'):
                        fit = solve(values, k, method)
                        self.assertEqual(len(fit.ends), k)
                        self.assertEqual(fit.ends[-1], n)
                        self.assertEqual(fit.sse, direct_sse(values, fit.ends))
                        if method == 'exact' or k <= 2:
                            self.assertEqual(fit.sse, minimum)
                    cases += 1
        self.assertEqual(cases, 642)

    def test_integer_translation_and_validation(self):
        series = [4, -3, 20, -10, 8, 9]
        for method in ('exact', 'greedy'):
            original = solve(series, 3, method)
            shifted = solve([10**20 + v for v in series], 3, method)
            self.assertEqual(original, shifted)
        for values, budget in [([], 1), ([9], 2), ([1], 0), ([True], 1), ([1.0], 1)]:
            with self.assertRaises(ValueError):
                solve(values, budget, 'exact')


if __name__ == '__main__':
    unittest.main()

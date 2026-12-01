import unittest
from fractions import Fraction
from itertools import product

from compass import BUDGETS, MedianPolicy, hard_search, schedules


class PolicyTests(unittest.TestCase):
    def test_exact_posterior_all_depth_four_transcripts(self):
        for size, odds in product((2, 5, 8), (3, 9)):
            for reports in product((True, False), repeat=4):
                policy = MedianPolicy(size, odds)
                history = []
                for report in reports:
                    # Direct likelihood from the whole history; no recursion or CDF.
                    scores = [odds ** sum((k < c) == b for c, b in history) for k in range(size)]
                    total = sum(scores)
                    expected = min(range(1, size), key=lambda c: abs(2 * sum(scores[:c]) - total))
                    self.assertEqual(expected, policy.query())
                    for n, d in ((1, 20), (1, 2), (19, 20)):
                        quantile = next(k for k in range(size)
                                        if Fraction(sum(scores[:k + 1]), total) >= Fraction(n, d))
                        self.assertEqual(quantile, policy.quantile(n, d))
                    history.append((expected, report))
                    policy.observe(expected, report)

    def test_hard_budgets_and_truth_at_endpoints(self):
        for truth, budget in product(range(64), BUDGETS):
            for repeats in schedules(budget).values():
                calls = []
                def ask(cut):
                    calls.append(cut)
                    return truth < cut
                self.assertEqual(truth, hard_search(64, repeats, ask))
                self.assertEqual(budget, len(calls))


if __name__ == "__main__":
    unittest.main()

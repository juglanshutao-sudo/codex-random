import itertools
import unittest
from fractions import Fraction

from canopy import expectation


def enumerate_mean(counts, depth):
    items = [i for i, count in enumerate(counts) for _ in range(count)]
    sizes = [len(set(draw)) for draw in itertools.combinations(items, depth)]
    return Fraction(sum(sizes), len(sizes))


class ExpectationTests(unittest.TestCase):
    def test_every_tiny_table(self):
        for counts in itertools.product(range(4), repeat=3):
            for depth in range(sum(counts) + 1):
                with self.subTest(counts=counts, depth=depth):
                    self.assertEqual(expectation(counts, depth), enumerate_mean(counts, depth))

    def test_expected_miniatures(self):
        self.assertEqual(expectation([3, 1], 2), Fraction(3, 2))
        self.assertEqual(expectation([2, 2], 2), Fraction(5, 3))

    def test_reject_bad_input(self):
        for counts, depth in [([1, -1], 0), ([1.5], 1), ([1], -1), ([1], 2), ([True], 0)]:
            with self.subTest(counts=counts, depth=depth), self.assertRaises(ValueError):
                expectation(counts, depth)


class RegisteredTablesTests(unittest.TestCase):
    def test_all_counts_and_curve_bounds(self):
        from experiment import ROOT, SCENARIOS
        from run import read_counts
        for scenario in SCENARIOS:
            groups = read_counts(ROOT / "data" / f"{scenario}.csv")
            a, b = groups["A"], groups["B"]
            if scenario.startswith("r"):
                r = int(scenario[1:])
                self.assertEqual(a, ((600-24*r)//6,)*6 + (r,)*24)
            elif scenario == "equal":
                self.assertEqual(a, (56,)*6 + (1,)*24)
            else:
                self.assertEqual(a, (20,)*30)
            self.assertEqual(b, (20,)*18)
            for counts in (a, b):
                previous = Fraction(0)
                for m in range(sum(counts)+1):
                    e = expectation(counts, m)
                    self.assertLessEqual(previous, e)
                    self.assertLessEqual(e, min(m, len(counts)))
                    previous = e
                self.assertEqual(previous, len(counts))

import itertools
import unittest
from fractions import Fraction

from secretary import POLICIES, exact, select


def exhaustive(counts, weights, skip, rule):
    """Enumerate labelled permutations, giving peers fixed distinct priorities.

    Arrival probabilities depend only on grade. Label permutations within each
    grade are equiprobable and exhaust all independent peer-priority orders.
    """
    labels = [(g, label) for g, count in enumerate(counts) for label in range(count)]
    score = Fraction()
    for seq in itertools.permutations(labels):
        mass = Fraction(1)
        available = sum(weights[g] for g, _ in seq)
        for grade, _ in seq:
            mass *= Fraction(weights[grade], available)
            available -= weights[grade]
        for i in range(skip, len(labels)):
            grade, label = seq[i]
            previous = seq[:i]
            if rule == "random":
                take = all((grade, label) > pair for pair in previous)
            elif rule == "strict":
                take = all(grade > g for g, _ in previous)
            else:
                take = all(grade >= g for g, _ in previous)
            if take:
                if grade == len(counts) - 1:
                    score += mass
                break
    return score


class Rules(unittest.TestCase):
    def test_scores_against_label_enumeration(self):
        for counts, weights in [((1, 2, 2), (3, 1, 2)), ((3, 1), (1, 1)), ((1, 1, 1), (1, 1, 1))]:
            for skip in range(sum(counts)):
                for rule in POLICIES:
                    with self.subTest(counts=counts, skip=skip, rule=rule):
                        self.assertEqual(exact(counts, weights, skip, rule),
                                         exhaustive(counts, weights, skip, rule))

    def test_no_ties_classical_finite_n(self):
        n = 7
        for skip in range(1, n):
            formula = Fraction(skip, n) * sum(Fraction(1, j) for j in range(skip, n))
            for rule in POLICIES:
                self.assertEqual(exact((1,) * n, (1,) * n, skip, rule), formula)

    def test_all_tied(self):
        self.assertEqual(exact((5,), (9,), 3, "strict"), 0)
        self.assertEqual(exact((5,), (9,), 3, "weak"), 1)
        self.assertEqual(exact((5,), (9,), 3, "random"), Fraction(2, 5))

    def test_online_decision(self):
        def stream():
            yield 8, 0
            yield 8, 1
            raise AssertionError("read after stop")
        self.assertEqual(select(stream(), 1, "weak"), 1)
        self.assertEqual(select(stream(), 1, "random"), 1)
        self.assertIsNone(select([(9, 7), (8, 4)], 1, "strict"))

    def test_invalid_inputs(self):
        for counts, weights, skip in [((), (), 0), ((2,), (1,), 2), ((1,), (0,), 0),
                                       ((2, 2), (1,), 1), ((100, 2), (1, 2), 1),
                                       ((1.5,), (1,), 1), ((1,) * 16, (1,) * 16, 2)]:
            with self.assertRaises(ValueError):
                exact(counts, weights, skip, "strict")
        with self.assertRaises(ValueError):
            exact((2,), (1,), 1, "missing")


if __name__ == "__main__":
    unittest.main()

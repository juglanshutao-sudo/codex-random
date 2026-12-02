"""Deliberately slow oracle. Enumerate ordered slots occupied by physical wheel IDs."""
from collections import Counter, defaultdict
from fractions import Fraction
from itertools import permutations
from math import prod
import random
import unittest

from ratio_foundry import solve


def oracle(wheels, target, allowed):
    rows = {}
    for size in allowed:
        classes = {}
        for ids in permutations(range(len(wheels)), 2 * size):
            a = tuple(wheels[i] for i in ids[::2])
            b = tuple(wheels[i] for i in ids[1::2])
            classes[tuple(sorted(a)), tuple(sorted(b))] = Fraction(prod(b), prod(a))
        if not classes:
            continue
        error = min(abs(value - target) / target for value in classes.values())
        best = Counter(str(r) for r in classes.values() if abs(r - target) / target == error)
        rows[size] = (len(classes), str(error), dict(best))
    return rows


class Oracle(unittest.TestCase):
    def test_small_random_and_counterexamples(self):
        rng = random.Random(558)
        fixtures = [([12, 12, 18, 24], Fraction(3, 2), "either"),
                    ([17, 19, 21, 23, 25, 27], Fraction(123, 100), "same"),
                    ([5, 5, 5, 5, 5, 5], Fraction(1), "either")]
        for _ in range(33):
            wheels = rng.choices((11, 13, 17, 19, 23), k=rng.randint(2, 7))
            fixtures.append((wheels, Fraction(rng.randint(1, 16), rng.randint(1, 16)),
                             rng.choice(["same", "opposite", "either"])))
        for wheels, target, direction in fixtures:
            with self.subTest(wheels=wheels, target=target, direction=direction):
                stock = Counter(wheels)
                job = dict(stock={str(t): q for t, q in stock.items()}, target=str(target),
                           max_stages=3, direction=direction)
                result = solve(job)
                expected = oracle(wheels, target, [s for s in (1, 2, 3) if
                                  direction == "either" or ("same" if s % 2 == 0 else "opposite") == direction])
                self.assertEqual({r["stages"]: (r["allocations"], r["relative_error"], r["best_ratios"])
                                 for r in result["by_stage"]}, expected)
                # Pairwise dominance directly, including exact results at larger depths.
                front = [s for s, (_, e, _) in expected.items()
                         if not any(t < s and Fraction(other[1]) <= Fraction(e) for t, other in expected.items())]
                self.assertEqual([r["stages"] for r in result["frontier"]], front)
                for row in result["by_stage"]:
                    for w in row["witnesses"]:
                        a, b = zip(*w["pairs"])
                        self.assertLessEqual(Counter(a + b), stock)
                        self.assertEqual(Fraction(prod(b), prod(a)), Fraction(w["reduction"]))
                        self.assertEqual(Fraction(prod(-x for x in a), prod(b)), Fraction(w["signed_output_per_input"]))

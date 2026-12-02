import itertools
import random
import unittest

from shelf import solve, check_witness, validate
from experiment import family, subset_dp


class SolverTests(unittest.TestCase):
    def test_volume_witness_and_cutoff(self):
        items = [6, 5, 3, 2, 2, 2]
        limited = solve(10, items, 0)
        self.assertEqual((limited["lower"], limited["upper"]), (2, 3))
        result = solve(10, items)
        self.assertEqual((result["lower"], result["upper"]), (2, 2))
        self.assertEqual(len(result["ffd"]["bins"]), 3)
        self.assertEqual(len(result["bfd"]["bins"]), 3)
        check_witness(10, items, result["witness"])

    def test_dp_crosscheck(self):
        combinations = (v for n in range(1, 7) for v in
                        itertools.combinations_with_replacement(range(1, 6), n))
        rng = random.Random(41)
        random_cases = ([rng.randint(1, 7) for _ in range(10)] for _ in range(100))
        for items in itertools.chain(combinations, random_cases):
            with self.subTest(items=items):
                result = solve(7, items)
                expected = subset_dp(7, items)
                self.assertEqual((result["lower"], result["upper"]), (expected, expected))
                for bins in (result["witness"], result["ffd"]["bins"], result["bfd"]["bins"]):
                    check_witness(7, items, bins)
                self.assertLessEqual(9 * len(result["ffd"]["bins"]), 11 * expected + 6)

    def test_control_and_invariance(self):
        for label, optimum in [("pairs", 9), ("triples", 6)]:
            items = family(label, 20261202)
            result = solve(60, items)
            self.assertEqual((result["lower"], result["upper"]), (optimum, optimum))
            transformed = solve(120, [v * 2 for v in reversed(items)])
            for key in ("ffd", "bfd"):
                self.assertEqual(len(result[key]["bins"]), len(transformed[key]["bins"]))
                self.assertEqual(result[key]["probes"], transformed[key]["probes"])

    def test_invalid(self):
        for capacity, items in [(True, []), (0, []), (7, [False]), (7, [-1]),
                                (7, [8]), (7, [1.0]), (7, [1] * 101)]:
            with self.assertRaises(ValueError):
                validate(capacity, items)
        for bins in ([[0, 1]], [[0], [0]], [[], [0], [1]], [[1]], [[1], [2]]):
            with self.assertRaises(ValueError):
                check_witness(5, [4, 4], bins)

    def test_empty(self):
        result = solve(2, [])
        self.assertEqual((result["lower"], result["upper"], result["witness"]), (0, 0, []))

import itertools
from collections import Counter
from fractions import Fraction
import random
import subprocess
import sys
import unittest

from rankribbon import Medoid, Reservoir
from study import FAMILIES, ORDERS, interval, permute, population


class RankTests(unittest.TestCase):
    def test_hand_ties(self):
        data = [-2, 0, 0, 0, 7]
        self.assertEqual(interval(data, 0), (2, 4))
        self.assertEqual(interval(data, 7), (5, 5))
        with self.assertRaises(ValueError):
            interval(data, 5)

    def test_exhaustive_prefixes(self):
        for sequence in itertools.product(range(3), repeat=5):
            for capacity in (1, 2, 3, 6):
                sketch = Medoid(capacity)
                sample = Reservoir(capacity, 47)
                for length, value in enumerate(sequence, 1):
                    sketch.add(value)
                    sample.add(value)
                    ordered = sorted(sequence[:length])
                    self.assertLessEqual(len(sketch.values), capacity)
                    self.assertEqual(list(sketch.values), sorted(set(sketch.values)))
                    self.assertEqual(sum(sketch.weights), length)
                    self.assertTrue(all(w > 0 for w in sketch.weights))
                    self.assertEqual(len(sample.values), min(capacity, length))
                    for rank, exact in enumerate(ordered, 1):
                        predicted = sketch.quantile(rank, length)
                        self.assertIn(predicted, ordered)
                        indexes = [i for i, v in enumerate(ordered, 1) if v == predicted]
                        low, high = interval(ordered, predicted)
                        self.assertEqual(max(low-rank, rank-high, 0), min(abs(rank-i) for i in indexes))
                        if len(set(ordered)) <= capacity:
                            self.assertEqual(predicted, exact)
                        if length <= capacity:
                            self.assertEqual(sample.quantile(rank, length), exact)

    def test_uniform_subsets(self):
        # 3 * 4 * 5 equally likely decisions for a capacity-2, length-5 stream.
        counts = Counter()
        for decisions in itertools.product(range(3), range(4), range(5)):
            it = iter(decisions)
            sample = Reservoir(2)
            sample.random.randrange = lambda n: next(it)
            for value in range(5):
                sample.add(value)
            counts[tuple(sorted(sample.values))] += 1
        self.assertEqual(len(counts), 10)
        self.assertEqual({Fraction(v, 60) for v in counts.values()}, {Fraction(1, 10)})

    def test_seed_and_orders(self):
        for family in FAMILIES:
            values = population(family)
            for order in ORDERS:
                self.assertEqual(sorted(permute(values, order)), sorted(values))
        left, right = Reservoir(8, 19), Reservoir(8, 19)
        for value in range(111):
            left.add(value)
            right.add(value)
        self.assertEqual(left.values, right.values)
        self.assertEqual(permute([1,2,3,4,5], "extremes"), [1,5,2,4,3])

    def test_cli(self):
        command = [sys.executable, "rankribbon.py", "--percent", "0", "50", "100"]
        good = subprocess.run(command, input="-1\n2\n2\n", capture_output=True, text=True)
        self.assertEqual(good.returncode, 0)
        self.assertIn('"0": -1, "50": 2, "100": 2', good.stdout)
        for invalid in ("", "0\n?\n", str(1 << 63)):
            result = subprocess.run(command, input=invalid, capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(result.stdout, "")

    def test_boundaries(self):
        with self.assertRaises(ValueError):
            Medoid(0)
        sketch = Medoid(2)
        for value in (-(1<<63), (1<<63)-1):
            sketch.add(value)
        self.assertEqual(sketch.quantile(0), -(1<<63))
        self.assertEqual(sketch.quantile(100), (1<<63)-1)
        for probability in (-1, 101):
            with self.assertRaises(ValueError):
                sketch.quantile(probability)


if __name__ == "__main__":
    unittest.main()

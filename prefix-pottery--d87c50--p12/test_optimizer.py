from itertools import combinations_with_replacement
import unittest

from pottery import optimal_lengths
from oracle import minimum


class OptimizerTests(unittest.TestCase):
    def test_exhaustive(self):
        cases = 0
        for n in range(1, 7):
            for cap in range(1, 5):
                if n > 1 << cap:
                    continue
                for counts in combinations_with_replacement((1, 2, 5), n):
                    lengths = optimal_lengths(dict(enumerate(counts)), cap)
                    self.assertEqual(set(lengths), set(range(n)))
                    self.assertTrue(all(1 <= d <= cap for d in lengths.values()))
                    self.assertLessEqual(sum(1 << (cap-d) for d in lengths.values()), 1 << cap)
                    cost = sum(counts[s] * d for s, d in lengths.items())
                    self.assertEqual(cost, minimum(counts, cap), (counts, cap, lengths))
                    cases += 1
        print(f"oracle matched {cases} histograms/caps; 1..6 symbols, 1..4 bits")

    def test_edge_weights(self):
        self.assertEqual(optimal_lengths({4: 0}, 1), {})
        self.assertEqual(optimal_lengths({0: 0, 101: 10**200}, 255), {101: 1})
        with self.assertRaises(ValueError):
            optimal_lengths({s: 1 for s in range(5)}, 2)
        counts = {n: 2**n for n in range(8)}
        lengths = optimal_lengths(counts, 4)
        self.assertEqual(lengths, optimal_lengths(dict(reversed(counts.items())), 4))
        self.assertEqual(max(lengths.values()), 4)
        self.assertEqual(max(optimal_lengths(counts, 8).values()), 7)
        for counts, cap in [({256: 1}, 2), ({0: -1}, 2), ({0: True}, 2), ({1: 3}, 0),
                            ({1: 2}, 256), ({1: 2}, True), ({True: 1}, 2)]:
            with self.assertRaises(ValueError):
                optimal_lengths(counts, cap)

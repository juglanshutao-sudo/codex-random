import itertools
import unittest
from collections import Counter

from sampling import Alias, Cumulative, audit, expected_bisections


class SamplerTests(unittest.TestCase):
    def test_enumerate_all_tickets(self):
        checked = 0
        for n in range(1, 6):
            for weights in itertools.product(range(4), repeat=n):
                if not any(weights):
                    continue
                alias, cdf = Alias(weights), Cumulative(weights)
                audit(weights, cdf, alias)
                for table, factor in ((alias, n), (cdf, 1)):
                    counts = Counter(map(table.decode, range(table.tickets)))
                    self.assertEqual([counts[i] for i in range(n)], [factor*w for w in weights])
                checked += 1
        self.assertEqual(checked, 1359)

    def test_wide_and_single_live(self):
        for weights in ([2**80, 1, 1], [0, 0, 5, 0], [1], [7] * 19):
            cdf, alias = Cumulative(weights), Alias(weights)
            audit(weights, cdf, alias)
            offset = 0
            for i, weight in enumerate(weights):
                if weight:
                    self.assertEqual(cdf.decode(offset), i)
                    self.assertEqual(cdf.decode(offset + weight - 1), i)
                offset += weight

    def test_corruption(self):
        weights = [0, 1, 3]
        cdf, alias = Cumulative(weights), Alias(weights)
        alias.cut[0] = 1
        with self.assertRaisesRegex(ValueError, "mass"):
            audit(weights, cdf, alias)

    def test_invalid_weights(self):
        for bad in ([], [0, 0], [1, -1], [1.0], [True]):
            for cls in (Cumulative, Alias):
                with self.assertRaises(ValueError):
                    cls(bad)

    def test_operation_oracle(self):
        self.assertEqual(expected_bisections([0, 5], Cumulative([0, 5])), 2)
        self.assertEqual(expected_bisections([0, 0, 5], Cumulative([0, 0, 5])), 2)

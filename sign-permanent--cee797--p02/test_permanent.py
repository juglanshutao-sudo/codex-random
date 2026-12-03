import itertools
import random
import unittest
from collections import Counter
from math import prod
from importlib.util import find_spec


def leibniz(matrix, signed=True):
    total = 0
    for p in itertools.permutations(range(len(matrix))):
        inversions = sum(a > b for a, b in itertools.combinations(p, 2))
        total += (-1 if signed and inversions % 2 else 1) * prod(row[j] for row, j in zip(matrix, p))
    return total


class Arithmetic(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(find_spec('permanent'), '需实现精确整数模块 permanent')
        import permanent
        self.lib = permanent

    def test_det_permutation_oracle(self):
        rng = random.Random(20261202)
        fixtures = [[], [[0]], [[0, -1], [3, 0]], [[0, 0], [2, 3]]]
        for n in range(1, 7):
            fixtures += [[[rng.randrange(-2, 3) for _ in range(n)] for _ in range(n)] for _ in range(15)]
        for matrix in fixtures:
            self.assertEqual(self.lib.determinant(matrix), leibniz(matrix))

    def test_permanent_3x3_exhaustive(self):
        for bits in itertools.product(range(2), repeat=9):
            matrix = [bits[i:i + 3] for i in (0, 3, 6)]
            self.assertEqual(self.lib.matchings(matrix), leibniz(matrix, False))
        self.assertEqual(self.lib.matchings([]), 1)

    def test_signed_distribution_2x2(self):
        counts = Counter()
        for a, b, c, d in itertools.product([-1, 1], repeat=4):
            counts[self.lib.determinant([[a, b], [c, d]]) ** 2] += 1
        self.assertEqual(counts, {0: 8, 4: 8})


if __name__ == '__main__':
    unittest.main()

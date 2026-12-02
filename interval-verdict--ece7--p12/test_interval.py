"""Independent endpoint-word oracle and CLI regressions."""
import itertools
import unittest

try:
    import algebra
except ImportError:
    algebra = None

# Each group of letters occupies one instant. ab and cd are two intervals.
WORDS = {
    'a b c d': 'before', 'a bc d': 'meets', 'a c b d': 'overlaps',
    'ac b d': 'starts', 'c a b d': 'during', 'c a bd': 'finishes',
    'ac bd': 'equals', 'a c bd': 'finished_by', 'a c d b': 'contains',
    'ac d b': 'started_by', 'c a d b': 'overlapped_by', 'c ad b': 'met_by',
    'c d a b': 'after',
}

def oracle(a, b):
    ends = a + b
    word = ' '.join(''.join(c for c, value in zip('abcd', ends) if value == rank)
                    for rank in sorted(set(ends)))
    return WORDS[word]

class AlgebraTest(unittest.TestCase):
    def test_all_compositions_and_inverses(self):
        self.assertIsNotNone(algebra, 'algebra module required')
        points = list(itertools.combinations(range(6), 2))
        expected = {}
        for a, b, c in itertools.product(points, repeat=3):
            x, y = oracle(a, b), oracle(b, c)
            expected.setdefault((x, y), set()).add(oracle(a, c))
        self.assertEqual(len(expected), 169)
        for (x, y), values in expected.items():
            self.assertEqual(algebra.compose(frozenset([x]), frozenset([y])), values)
        for a,b in itertools.product(points, repeat=2):
            self.assertEqual(algebra.INVERSE[oracle(a,b)], oracle(b,a))

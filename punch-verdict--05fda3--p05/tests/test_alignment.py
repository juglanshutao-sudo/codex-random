import itertools
import math
import unittest

from alignment import Alignment


def brute(course, punches):
    for k in range(min(len(course), len(punches)), -1, -1):
        result = set()
        for left in itertools.combinations(range(len(course)), k):
            for right in itertools.combinations(range(len(punches)), k):
                pairs = tuple(zip(left, right))
                if all(punches[j] in course[i] for i, j in pairs):
                    result.add(pairs)
        if result:
            return result


class AlignmentTest(unittest.TestCase):
    def test_exhaustive(self):
        cases = [s for size in range(5) for s in itertools.product("AB", repeat=size)]
        for course, punches in itertools.product(cases, repeat=2):
            accepts = [(c,) for c in course]
            oracle = brute(accepts, punches)
            model = Alignment(accepts, punches)
            self.assertEqual(model.best, len(next(iter(oracle))))
            self.assertEqual(model.count, len(oracle), (course, punches))
            self.assertEqual({tuple(model.witness(i)) for i in range(1, model.count + 1)}, oracle)

    def test_large_family(self):
        model = Alignment([("31",)] * 30, ["31"] * 60)
        self.assertEqual(model.count, math.comb(60, 30))
        self.assertEqual(model.witness(model.count), list(zip(range(30), range(30, 60))))
        with self.assertRaises(ValueError):
            model.witness(model.count + 1)

    def test_position_alias(self):
        route = [("31", "131"), ("31",), ("45",)]
        card = ["31", "131", "45"]
        model = Alignment(route, card)
        self.assertEqual({tuple(model.witness(i)) for i in range(1, model.count + 1)}, brute(route, card))

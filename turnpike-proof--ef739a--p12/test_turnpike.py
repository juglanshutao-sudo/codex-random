from collections import defaultdict
from copy import deepcopy
from itertools import combinations, combinations_with_replacement
import json
from pathlib import Path
import unittest

from turnpike import independent_solutions, reconstruct, solve, verify


def distances(coords):
    return tuple(sorted(y - x for x, y in combinations(coords, 2)))


class RulerTests(unittest.TestCase):
    def test_all_integer_rulers_up_to_width_ten(self):
        oracle = defaultdict(set)
        for w in range(1, 11):
            for mask in range(1 << (w - 1)):
                p = (0, *(i for i in range(1, w) if mask & (1 << (i-1))), w)
                reflected = tuple(sorted(w - t for t in p))
                oracle[distances(p)].add(min(p, reflected))
        for bag, expected in oracle.items():
            self.assertEqual(set(reconstruct(list(bag))), expected)
            self.assertEqual(independent_solutions(list(bag)), expected)

    def test_including_impossible_bags(self):
        # All 4-mark candidate bags with entries from 1..5, including impossible ones.
        oracle = defaultdict(set)
        for p in combinations(range(6), 4):
            if p[0] == 0:
                oracle[distances(p)].add(min(p, tuple(sorted(p[-1] - v for v in p))))
        for bag in combinations_with_replacement(range(1, 6), 6):
            self.assertEqual(set(reconstruct(list(bag))), oracle[bag])
            self.assertEqual(independent_solutions(list(bag)), oracle[bag])

    def test_homometric_and_tampering(self):
        bag = json.loads((Path(__file__).parent / "examples/homometric.json").read_text())
        result = solve(bag)
        self.assertEqual([s["points"] for s in result["solutions"]],
                         [[0,1,4,10,12,17], [0,1,8,11,13,17]])
        self.assertTrue(verify(bag, result)["verified"])
        for mutate in (lambda r: r["solutions"].pop(),
                       lambda r: r["solutions"].append(r["solutions"][0]),
                       lambda r: r["solutions"][0]["pairs"][0].__setitem__(2, True),
                       lambda r: r["solutions"][0]["pairs"].__setitem__(0,r["solutions"][0]["pairs"][1])):
            forged = deepcopy(result)
            mutate(forged)
            with self.assertRaises(ValueError):
                verify(bag, forged)

    def test_boundaries(self):
        for bag, answer in [([], [(0,)]), ([10**60], [(0,10**60)]),
                            ([2,1,1], [(0,1,2)]), ([1,1,3], []), ([1,2], [])]:
            self.assertEqual(reconstruct(bag), answer)
            self.assertEqual(verify(bag, solve(bag))["canonical_solutions"], len(answer))
        for bag in ([False], [0], [-1], [1.0], {}, None):
            with self.assertRaises(ValueError):
                solve(bag)


if __name__ == "__main__":
    unittest.main()

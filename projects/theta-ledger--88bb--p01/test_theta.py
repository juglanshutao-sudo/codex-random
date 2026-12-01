import itertools
import unittest

import numpy as np
from theta import Plan, exact, signature, similarity


class SketchTests(unittest.TestCase):
    def test_merge_exhaustive(self):
        universe = range(5)
        sets = [s for n in range(6) for s in itertools.combinations(universe, n)]
        for k in (1, 3, 5):
            plan = Plan(k, 47)
            sketches = {s: signature(s, plan, "bottom") for s in sets}
            for a, b in itertools.product(sets, repeat=2):
                merged = signature(sorted(set(a) | set(b)), plan, "bottom").ranks
                shared = set(sketches[a].ranks) & set(sketches[b].ranks)
                want = sum(x in shared for x in merged) / len(merged) if len(merged) else 1.
                got = similarity(sketches[a], sketches[b])
                self.assertEqual(got, want)
                if len(set(a) | set(b)) <= k:
                    self.assertEqual(got, exact(a, b))

    def test_bounds_and_duplicates(self):
        for kind in ("bottom", "minhash"):
            plan = Plan(3, 12)
            full = signature([0, 2**64 - 1, 3, 3], plan, kind)
            self.assertLessEqual(full.ranks.nbytes, 24)
            self.assertEqual(similarity(full, signature([3, 0, 2**64 - 1], plan, kind)), 1)
            self.assertEqual(similarity(full, signature([], plan, kind)), 0)
            self.assertEqual(similarity(signature([], plan, kind), signature([], plan, kind)), 1)

    def test_reject_incompatible(self):
        s = signature([1], Plan(2, 1), "bottom")
        for k, seed, kind in [(3, 1, "bottom"), (2, 2, "bottom"), (2, 1, "minhash")]:
            with self.assertRaises(ValueError):
                similarity(s, signature([1], Plan(k, seed), kind))

    def test_invalid_inputs(self):
        for seq in ([True], [-1], [3.14], [2**64], np.array([[1, 3]])):
            with self.assertRaises(ValueError):
                signature(seq, Plan(2, 1), "bottom")
        for budget in (0, -1):
            with self.assertRaises(ValueError):
                Plan(budget, 1)


if __name__ == '__main__':
    unittest.main()

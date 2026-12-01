import itertools
import unittest

from stitch import assemble


class IdentityWalk(unittest.TestCase):
    def test_every_order_and_direction(self):
        edges = [(81, [1, 2]), (82, [2, 3]), (83, [3, 4]), (84, [4, 1])]
        for order in itertools.permutations(edges):
            for reverse in itertools.product([False, True], repeat=4):
                ways = {i: n[::-1] if rev else n for (i, n), rev in zip(order, reverse)}
                rings, errors = assemble(ways)
                self.assertFalse(errors)
                walk, ids = rings[0]
                self.assertEqual(walk[0], walk[-1])
                self.assertEqual(set(walk), {1, 2, 3, 4})
                self.assertEqual(set(ids), set(ways))

    def test_bad_degrees(self):
        rings, defects = assemble({10: [1, 2], 12: [2, 3], 14: [2, 4]})
        self.assertFalse(rings)
        self.assertEqual(defects, [(1, [10]), (2, [10, 12, 14]), (3, [12]), (4, [14])])

    def test_sound_component_survives_unrelated_gap(self):
        ways = {10: [1, 2], 11: [3, 2], 12: [3, 1], 30: [7, 8]}
        rings, defects = assemble(ways)
        self.assertEqual(rings, [([1, 2, 3, 1], [10, 11, 12])])
        self.assertEqual(defects, [(7, [30]), (8, [30])])

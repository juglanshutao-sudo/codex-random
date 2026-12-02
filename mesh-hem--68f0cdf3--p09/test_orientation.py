import itertools
import unittest

from topology import analyze


TETRA = [[1, 3, 2], [1, 2, 4], [2, 3, 4], [3, 1, 4]]
MOBIUS = [[1, 3, 4, 2], [3, 5, 6, 4], [5, 2, 1, 6]]
BOOK = [[1, 2, 3], [2, 1, 4], [1, 2, 5]]


def orientations(rings):
    return analyze(dict(enumerate(rings, 1)))['orientation']['components']


def directions(ring):
    return list(zip(ring, ring[1:] + ring[:1]))


def reverse_selected(rings, ids):
    return [ring[::-1] if i in ids else ring for i, ring in enumerate(rings, 1)]


def brute_consistent(rings):
    # Independent oracle: materialize actual flipped boundaries and inspect edge pairs.
    sides = [side for ring in rings for side in directions(ring)]
    for side in sides:
        if sides.count(side) + sides.count(side[::-1]) == 2 and sides.count(side) == 2:
            return False
    return True


class OrientationTests(unittest.TestCase):
    def test_tetra_minimum_flips_against_exhaustive_sign_choices(self):
        for bits in itertools.product((0, 1), repeat=len(TETRA)):
            rings = reverse_selected(TETRA, {i for i, bit in enumerate(bits, 1) if bit})
            result, = orientations(rings)
            proposed = result['flip_faces']
            self.assertTrue(brute_consistent(reverse_selected(rings, proposed)))
            self.assertEqual(len(proposed), min(sum(bits), len(bits) - sum(bits)))
            self.assertEqual(result['status'], 'repairable' if proposed else 'consistent')
            if sum(bits) == 2:
                self.assertNotIn(1, proposed)

    def test_conflict_witness_closes_and_has_odd_parity_on_original_faces(self):
        for rings in [MOBIUS, reverse_selected(MOBIUS, [1]),
                      [[1, 2, 3, 4, 5], [1, 2, 4, 3, 6]]]:
            with self.subTest(rings=rings):
                self.assertFalse(any(brute_consistent(reverse_selected(rings, mask))
                                     for n in range(len(rings) + 1)
                                     for mask in itertools.combinations(range(1, len(rings)+1), n)))
                result, = orientations(rings)
                self.assertEqual(result['status'], 'conflict')
                self.assertIsNone(result['flip_faces'])
                w = result['conflict_cycle']
                self.assertEqual(w['faces'][0], w['faces'][-1])
                self.assertEqual(len(w['edges']), len(w['faces']) - 1)
                parity = 0
                for f, g, side in zip(w['faces'], w['faces'][1:], w['edges']):
                    uv = tuple(side)
                    left, right = directions(rings[f-1]), directions(rings[g-1])
                    self.assertTrue(uv in left or uv[::-1] in left)
                    self.assertTrue(uv in right or uv[::-1] in right)
                    parity ^= (uv in left) == (uv in right)
                self.assertEqual(parity, 1)

    def test_open_edges_nonmanifold_edge_and_disjoint_components(self):
        comps = orientations(BOOK + [[10, 11, 12], [10, 11, 13]])
        self.assertEqual([c['faces'] for c in comps], [[1], [2], [3], [4, 5]])
        for c in comps[:3]:
            self.assertEqual(c['nonmanifold_edges'], [[1, 2]])
            self.assertEqual(c['boundary_edges'], 2)
        self.assertEqual(comps[-1]['flip_faces'], [5])
        self.assertEqual(comps[-1]['boundary_edges'], 4)
        self.assertFalse(comps[-1]['nonmanifold_edges'])

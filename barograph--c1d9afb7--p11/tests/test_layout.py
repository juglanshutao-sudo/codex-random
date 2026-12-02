import itertools
import math
import unittest

from layout import break_lines, line_cost, place_measure, profile


class LayoutTest(unittest.TestCase):
    def test_dense_and_sparse_profile(self):
        dense = profile([[ (i, False) for i in range(0, 32, 2)]], 32)
        sparse = profile([[ (0, False), (16, False)]], 32)
        self.assertGreater(dense.ideal, sparse.ideal)
        self.assertGreater(dense.minimum, sparse.minimum)

    def test_measure_width_exact_and_onset_clearance(self):
        p = profile([[(0, True), (12, False)], [(0, False), (8, False), (16, False), (24, False)]], 32)
        self.assertEqual(p.onsets, (0, 8, 12, 16, 24))
        xs = place_measure(p, p.minimum)
        self.assertGreaterEqual(xs[8]-xs[0], 6.0)
        self.assertGreaterEqual(p.minimum-xs[24], 4.0)
        self.assertGreaterEqual(xs[0], 3.5)

    def test_dp_matches_exhaustive_partitions(self):
        ps = [profile([[(t, False) for t in range(0, 32, step)]], 32)
              for step in (8, 4, 8, 16, 4, 2, 8, 8)]
        for width in (100, 125, 150, 177):
            systems = break_lines(ps, width)
            ends = [b for a,b in systems]
            def energy(ends):
                first = 0
                total = 0
                for end in ends:
                    group = ps[first:end]
                    if sum(p.minimum for p in group)>width:
                        return math.inf
                    total += line_cost(sum(p.ideal for p in group), width, len(group),
                                       end == len(ps), first == 0)
                    first = end
                return total
            reference = min(energy([*cuts, len(ps)]) for n in range(len(ps))
                            for cuts in itertools.combinations(range(1, len(ps)), n))
            self.assertAlmostEqual(energy(ends), reference)

    def test_oversized_bar_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "measure 1"):
            break_lines([profile([[(0, False)]], 32)], 4)

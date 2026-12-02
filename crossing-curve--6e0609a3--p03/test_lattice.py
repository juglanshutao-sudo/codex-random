import itertools
import math
import random
import unittest

from lattice import adjacency, bfs_crossing, binomial_survival, exact_counts, exact_curves, threshold


class GeometryTests(unittest.TestCase):
    def test_published_open_square_counts(self):
        expected = {
            1: [0, 1],
            2: [0, 0, 2, 4, 1],
            3: [0]*3 + [3, 22, 59, 67, 36, 9, 1],
            4: [0]*4 + [4, 60, 390, 1452, 3416, 5272, 5414, 3736, 1752, 560, 120, 16, 1],
        }
        for side, counts in expected.items():
            self.assertEqual(exact_counts(side), counts)

    def test_threshold_prefix_oracle(self):
        rng = random.Random(441)
        for side in (1, 2, 3, 8):
            n = side * side
            for _ in range(40):
                order = rng.sample(range(n), n)
                t = threshold(order, side, adjacency(side))
                occupied = [False]*n
                for k, site in enumerate(order, 1):
                    occupied[site] = True
                    self.assertEqual(bfs_crossing(occupied, side)[0], k >= t)

    def test_no_diagonal_or_row_wrap(self):
        for sites in ({0, 4, 8}, {2, 3, 6}):
            self.assertFalse(bfs_crossing([i in sites for i in range(9)], 3)[0])

    def test_binomial_tails(self):
        for n in (1, 4, 9, 25):
            for p in (0, .001, .25, .5, .9, .999, 1):
                tails = binomial_survival(n, p)
                for t in range(n+1):
                    expected = math.fsum(math.comb(n, k)*p**k*(1-p)**(n-k)
                                         for k in range(t, n+1))
                    self.assertAlmostEqual(tails[t], expected)

    def test_exact_probability_and_covariance_via_all_orders(self):
        ps = [.2, .55, .65]
        exact = exact_curves(2, ps)
        orders = list(itertools.permutations(range(4)))
        rows = [[binomial_survival(4, p)[threshold(order, 2, adjacency(2))] for p in ps]
                for order in orders]
        for i, p in enumerate(ps):
            self.assertAlmostEqual(exact['crossing'][i], 2*p*p-p**4)
            for j in range(len(ps)):
                observed = sum((r[i]-exact['crossing'][i])*(r[j]-exact['crossing'][j])
                               for r in rows)/len(rows)
                self.assertAlmostEqual(observed, exact['single_permutation_covariance'][i][j])

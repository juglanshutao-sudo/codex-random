import unittest
from fractions import Fraction as F
from itertools import product

from forecast import score
from policy import distribution, cost, optimal


class PlanningCosts(unittest.TestCase):
    def test_warmup_is_an_integer(self):
        for value in (True, .5, -1):
            with self.assertRaises(ValueError):
                score([1]*15, value)

    def test_distribution_matches_short_path_enumeration(self):
        p = F(1, 5)
        exact = [F(0)] * 16
        for path in product(range(6), repeat=3):
            mass = F(1)
            for k in path:
                mass *= 1-p if k == 0 else p/5
            exact[sum(path)] += mass
        self.assertEqual(distribution(p, 3), exact)

    def test_quantile_minimizes_cost_over_all_plans(self):
        for p in (F(0), F(1,20), F(3,20), F(3,10), F(1)):
            weights = distribution(p)
            self.assertEqual(sum(weights), 1)
            for shortage in (1,4,9):
                best = optimal(weights, shortage)
                grid = [cost(weights, k, shortage) for k in range(36)]
                self.assertEqual(grid.index(min(grid)), best)

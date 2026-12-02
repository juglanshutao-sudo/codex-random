import unittest
from fractions import Fraction
from itertools import permutations
from sumledger import CASES, METHODS, LARGE, neumaier, oracle, orders, pairwise, sequential
import math

class ReductionTests(unittest.TestCase):
    def test_permutation_counterexample(self):
        vectors = list(permutations([LARGE, 1., -LARGE]))
        self.assertEqual([sequential(x) for x in vectors].count(1.), 2)
        for values in vectors:
            self.assertEqual(oracle(values)[0], 1)
            self.assertEqual(neumaier(values), 1.)

    def test_pairwise_carry(self):
        self.assertEqual(pairwise([LARGE, 1., -LARGE, -1., 3.]), 3.)
        self.assertEqual(pairwise([]), 0.)

    def test_nested_counterexample(self):
        self.assertEqual(oracle(CASES['nested'])[0], 1)
        self.assertEqual(neumaier(CASES['nested']), 0.)
        self.assertEqual(math.fsum(CASES['nested']), 1.)

    def test_condition_for_zero(self):
        self.assertEqual(oracle([1., -1.]), (0, 'inf'))
        self.assertEqual(oracle([0.]), (0, 'undefined'))

    def test_rounding_is_distinct_from_exact(self):
        exact, condition = oracle([2.**53, 1.])
        self.assertEqual(condition, '1')
        self.assertEqual(float(exact), 2.**53)
        self.assertEqual(exact - Fraction(float(exact)), 1)

    def test_orders_preserve_indexes(self):
        for values in CASES.values():
            trials = list(orders(values))
            self.assertEqual(len(dict(trials)), 36)
            for _, order in trials:
                self.assertEqual(sorted(order), list(range(len(values))))
    def test_empty(self):
        for reducer in METHODS.values():
            self.assertEqual(reducer([]), 0.)

if __name__ == "__main__":
    unittest.main()

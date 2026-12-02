import math
import unittest
from fractions import Fraction
from itertools import product

from forward import Model, forward, exact_paths, decimal_log, fraction_log, logsum


class ForwardTests(unittest.TestCase):
    def setUp(self):
        self.model = Model([1, 2], [[1, 3], [0, 2]], [[2, 1, 0], [1, 4, 0]])

    def test_empty_short_and_impossible(self):
        for length in range(4):
            for seq in product(range(3), repeat=length):
                target = fraction_log(exact_paths(self.model, seq))
                self.assertEqual(target, decimal_log(self.model, seq))
                for mode in ('raw', 'scaled', 'log'):
                    result = forward(self.model, seq, mode)
                    if target == -math.inf:
                        self.assertEqual(result.logp, target)
                    else:
                        self.assertAlmostEqual(result.logp, target, places=12)

    def test_orientation_and_terminal_sum(self):
        self.assertEqual(exact_paths(self.model, [0, 1]), Fraction(349, 1350))
        self.assertAlmostEqual(forward(self.model, [0, 1], 'log').logp,
                               math.log(349 / 1350))

    def test_zero_incoming_column(self):
        model = Model([1, 0], [[1, 0], [1, 0]], [[1], [1]])
        for mode in ('raw', 'scaled', 'log'):
            self.assertEqual(forward(model, [0]*3, mode, 'nonzero').logp, 0)

    def test_work(self):
        seq = [0]*5
        full = forward(self.model, seq, 'log', 'full')
        sparse = forward(self.model, seq, 'log', 'nonzero')
        self.assertEqual((full.edges, sparse.edges), (16, 12))
        self.assertEqual(full.logp, sparse.logp)

    def test_logsum(self):
        self.assertEqual(logsum([-math.inf, -math.inf]), -math.inf)
        self.assertEqual(logsum([]), -math.inf)
        self.assertAlmostEqual(logsum([0, -42]), math.log1p(math.exp(-42)), places=26)

    def test_validation(self):
        for seq in ([-1], [3], [True], [0, 2, 3]):
            with self.assertRaises(ValueError):
                forward(self.model, seq, 'raw')
        for model in (([0], [[1]], [[1]]), ([1], [[-1]], [[1]]),
                      ([1], [[1]], [[]]), ([1, 1], [[1], [1]], [[1], [1]])):
            with self.assertRaises(ValueError):
                Model(*model)

    def test_subnormal_input_log(self):
        model = Model([1], [[1]], [[3, 10**324-3]])
        for length in (1, 10):
            seq = [0]*length
            self.assertLess(abs(forward(model, seq, 'log').logp - decimal_log(model, seq)), 1e-8)

    def test_nearly_certain_input_log(self):
        model = Model([1], [[1]], [[10**20, 1]])
        seq = [0]*300
        ref = decimal_log(model, seq)
        self.assertLess(abs(forward(model, seq, 'log').logp - ref), 1e-12 * abs(ref))

    def test_reference_precision_for_near_certain_symbol(self):
        model = Model([1], [[1]], [[10**160, 1]])
        self.assertEqual(decimal_log(model, [0]*10), 0.0)
        self.assertLess(abs(decimal_log(model, [0]*10, 420) + 1e-159), 1e-172)

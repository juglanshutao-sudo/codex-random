import math
import unittest

from rails import Pair, make_pairs, score, tune


class StiffStringTests(unittest.TestCase):
    def test_harmonic_control(self):
        pairs = make_pairs(220, 0, 0, 0.65)
        for ratio in tune(pairs, (1, 3, 5)).values():
            self.assertAlmostEqual(ratio, 1)
            self.assertLess(score(pairs, ratio, (2, 4, 6)), 1e-10)

    def test_matched_stiffness_exact_scale(self):
        for b in (0.00001, 0.0002, 0.001):
            pairs = make_pairs(220, b, 4*b, 2)
            expected = math.sqrt((1+4*b)/(1+b))
            self.assertAlmostEqual(tune(pairs, (1, 3, 5))["multi"], expected)
            self.assertLess(score(pairs, expected, range(1, 7)), 1e-10)

    def test_training_only_and_brute_force_local_optimum(self):
        pairs = make_pairs(220, .001, .0005, .65)
        modified = [pair if pair.k % 2 else Pair(pair.k, 88., 420., 5.) for pair in pairs]
        methods = tune(pairs, (1, 3, 5))
        self.assertEqual(methods, tune(modified, (1, 3, 5)))
        optimum = score(pairs, methods["multi"], (1, 3, 5))
        for cent in range(-60, 61):
            self.assertLessEqual(optimum, score(pairs, 2**(cent/1200), (1, 3, 5))+1e-10)

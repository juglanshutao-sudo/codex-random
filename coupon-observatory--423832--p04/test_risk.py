import itertools
import math
import unittest

from finite_risk import moments
from observatory import METHODS


class RiskTests(unittest.TestCase):
    def test_sequence_enumeration(self):
        # Enumerate ordered sequences. This has no occupancy-pair formulas.
        for probs in ((1.,), (.8, .2), (.1, .2, .7), (.25,) * 4):
            for n in range(1, 6):
                bias = dict.fromkeys(METHODS, 0.0)
                mse = bias.copy()
                for seq in itertools.product(range(len(probs)), repeat=n):
                    missing = set(range(len(probs))) - set(seq)
                    truth = sum(probs[i] for i in missing)
                    weight = math.prod(probs[i] for i in seq)
                    values = (sum(seq.count(i) == 1 for i in set(seq)) / n,
                              0, len(missing) / len(probs))
                    for method, value in zip(METHODS, values):
                        bias[method] += weight * (value - truth)
                        mse[method] += weight * (value - truth) ** 2
                for method in METHODS:
                    with self.subTest(probs=probs, n=n, method=method):
                        analytic_bias, analytic_mse = moments(probs, n, method)
                        self.assertAlmostEqual(analytic_bias, bias[method], places=13)
                        self.assertAlmostEqual(analytic_mse, mse[method], places=13)

    def test_one_draw_reversal_threshold(self):
        for probs in ((.8, .2), (.25,) * 4):
            diff = moments(probs, 1, 'singleton')[1] - moments(probs, 1, 'empirical')[1]
            self.assertAlmostEqual(diff, 2 * sum(p * p for p in probs) - 1)


if __name__ == '__main__':
    unittest.main()

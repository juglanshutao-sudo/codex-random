import itertools
import math
import unittest

import numpy as np

from engine import GaussianHMM, infer, viterbi


class ExhaustiveOracle(unittest.TestCase):
    def test_every_path(self):
        model = GaussianHMM([.65, .35], [[.88, .12], [.27, .73]], [0., 1.5], [.6, 1.2])
        values = np.array([.1, .7, 1.6, .9, -.5])
        paths = {}
        for path in itertools.product(range(2), repeat=len(values)):
            weight = model.initial[path[0]]
            for i, (state, value) in enumerate(zip(path, values)):
                if i:
                    weight *= model.transition[path[i - 1], state]
                var = model.variance[state]
                weight *= math.exp(-.5 * (value-model.mean[state])**2/var) / math.sqrt(2*math.pi*var)
            paths[path] = weight
        total = sum(paths.values())
        posterior = np.zeros((len(values), 2))
        transitions = np.zeros((2, 2))
        for path, weight in paths.items():
            for i, state in enumerate(path):
                posterior[i, state] += weight/total
                if i:
                    transitions[path[i - 1], state] += weight/total
        ll, actual, counts = infer(model, values)
        print(f"32-path oracle: abs(ll error)={abs(ll-math.log(total)):.2g}, "
              f"max posterior error={np.max(abs(actual-posterior)):.2g}, "
              f"max pair-count error={np.max(abs(counts-transitions)):.2g}")
        self.assertAlmostEqual(ll, math.log(total), places=10)
        np.testing.assert_allclose(actual, posterior, atol=1e-10, rtol=0)
        np.testing.assert_allclose(counts, transitions, atol=1e-10, rtol=0)
        self.assertEqual(tuple(viterbi(model, values)), max(paths, key=paths.get))

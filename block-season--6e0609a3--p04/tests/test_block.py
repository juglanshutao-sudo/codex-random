import itertools
from math import sqrt
from pathlib import Path
import unittest
from subprocess import run
import sys

import numpy as np

from block_season import block_means, bootstrap, oracle_se, read_series, stationary_series
from experiment import wilson

ROOT = Path(__file__).resolve().parents[1]


class EnumeratedDraws:
    """Use every ordered block-index tuple exactly once."""
    def integers(self, high, size):
        draws = np.array(list(itertools.product(range(high), repeat=size[1])))
        assert draws.shape == size
        return draws


class BootstrapTest(unittest.TestCase):
    def test_exact_moving_fixture_and_center(self):
        x = read_series(ROOT / "fixtures/edge.csv")
        result = bootstrap(x, 2, "moving", 9, EnumeratedDraws())
        self.assertAlmostEqual(result.bootstrap_center, 4 / 3)
        self.assertAlmostEqual(result.bootstrap_se**2, 16 / 9)
        self.assertAlmostEqual(result.lower, 2 - (3.6 - 4/3))
        self.assertAlmostEqual(result.upper, 2 + 4/3)

    def test_exact_fixed_fixture(self):
        x = read_series(ROOT / "fixtures/edge.csv")
        result = bootstrap(x, 2, "fixed", 4, EnumeratedDraws())
        self.assertAlmostEqual(result.bootstrap_center, 2)
        self.assertAlmostEqual(result.bootstrap_se, sqrt(2))
        self.assertAlmostEqual(result.lower, .15)
        self.assertAlmostEqual(result.upper, 3.85)

    def test_pool_enumeration(self):
        x = np.array([3, 4, -6, 9, 10, -1])
        for length in (1, 2, 3, 6):
            for method, stride in [("fixed", length), ("moving", 1)]:
                expected = [sum(x[i:i+length]) / length for i in range(0,len(x)-length+1,stride)]
                np.testing.assert_equal(block_means(x, length, method), expected)

    def test_length_one_reduces_to_iid(self):
        x = [.1, .8, .3, -1.2]
        intervals = [bootstrap(x, 1, m, 99, np.random.default_rng(13)) for m in ("iid","fixed","moving")]
        self.assertEqual(len(set(map(repr, intervals))), 1)

    def test_constant_and_single_block(self):
        for x, length in [([4]*8, 2), ([0,2,1,3], 4)]:
            for method in ("fixed", "moving"):
                res = bootstrap(x, length, method, 25, np.random.default_rng(98))
                self.assertEqual(res.lower, res.upper)
                self.assertEqual(res.bootstrap_se, 0)

    def test_extreme_finite_units(self):
        for magnitude in (1.e200, 1.e-200):
            x = [magnitude, -magnitude] * 2
            result = bootstrap(x, 1, "iid", 99, np.random.default_rng(1))
            self.assertAlmostEqual(result.bootstrap_se / magnitude, .5)
        constant = bootstrap([1.e308]*4, 2, "moving", 99, np.random.default_rng(1))
        self.assertEqual((constant.mean, constant.lower, constant.upper, constant.bootstrap_se),
                         (1.e308, 1.e308, 1.e308, 0.))

    def test_translation(self):
        x = np.array([1,0,3,4,-1,9])
        a, b = [bootstrap(x + shift, 2,"moving",301,np.random.default_rng(8)) for shift in (0,7)]
        self.assertAlmostEqual(a.upper + 7, b.upper)
        self.assertAlmostEqual(a.lower + 7, b.lower)
        self.assertAlmostEqual(a.bootstrap_se, b.bootstrap_se)

    def test_oracle_dense_covariance(self):
        for n in (1, 2, 7, 33):
            for rho in (-.97, 0., .71, .997):
                d = np.abs(np.arange(n)[:,None] - np.arange(n)[None,:])
                self.assertAlmostEqual(oracle_se(n,rho)**2, float((rho**d).mean()), places=13)

    def test_generator_initial_state_and_independence(self):
        for rho in (0., .97):
            x = stationary_series(6, rho, np.random.default_rng(71))
            z = np.random.default_rng(71).standard_normal(len(x))
            self.assertEqual(x[0], z[0])
            np.testing.assert_allclose((x[1:] - rho*x[:-1]) / sqrt(1-rho**2), z[1:], atol=1e-14)

    def test_invalid_series(self):
        for sample, length in [([0],1),([1,2,3],2),([1,np.inf],1),([2,3],0)]:
            with self.assertRaises(ValueError):
                block_means(sample, length, "moving")

    def test_wilson_boundaries(self):
        np.testing.assert_allclose(wilson(0,10), [0,.2775328], atol=1e-7)
        np.testing.assert_allclose(wilson(10,10), [.7224672,1], atol=1e-7)

    def test_cli_invalid_length(self):
        result = run([sys.executable, str(ROOT / "block_season.py"), str(ROOT / "fixtures/edge.csv"),
                      "--length", "3"], capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn("positive divisor", result.stderr)


if __name__ == "__main__":
    unittest.main()

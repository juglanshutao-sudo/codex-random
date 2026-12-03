import math
import random
import unittest
from fractions import Fraction

from run import experiment, measure, population, validate
from v0.check import witness


class BenchTests(unittest.TestCase):
    def test_witness(self):
        w = witness()
        self.assertTrue(w["equal_pair_readings"])
        self.assertEqual(Fraction(w["world_2_sample_variances"][0]) -
                         Fraction(w["world_1_sample_variances"][0]), Fraction(32,7))

    def test_covariance_oracle(self):
        # Equal contributions and uncorrelated clocks: E(hat_A)=1, Var=5/(n-1).
        a = population([1,1,1], [0,0,0], 11)[0]
        self.assertAlmostEqual(a["hat_mse"], .5)
        self.assertAlmostEqual(a["base_mse"], 1.8)
        a = population([1,1.7,.8],[1.5,3,0],96)[0]
        self.assertAlmostEqual(a["hat_expectation"], -1.25)

    def test_common_mode_invisible(self):
        self.assertEqual(measure(random.Random(8), 30, [0,0,0], [3,3,3]),
                         ([0.,0.,0.], [0.,0.,0.]))

    def test_small_signal_with_large_common_loading(self):
        sigma = [1e-13,2e-13,3e-13]
        independent = measure(random.Random(47), 96, sigma, [0,0,0])
        shifted = measure(random.Random(47), 96, sigma, [1e6]*3)
        self.assertEqual(independent, shifted)
        self.assertGreater(min(shifted[1]), 0.0)

    def test_tiny_pivot_theory_and_exact_sample(self):
        for sigma in (1e-3, 1e-5):
            self.assertTrue(math.isclose(population([sigma,1e6,0],[0]*3,96)[0]
                                         ["hat_expectation"],sigma*sigma,rel_tol=1e-15))
        # Orthogonal four-point signals yield a small A variance despite a large B.
        class Fixed:
            def __init__(self):
                self.samples = iter([0, .001, 1e6, 0, 0,-.001,1e6,0,
                                     0,.001,-1e6,0,0,-.001,-1e6,0])
            def gauss(self,mean,sigma):
                return next(self.samples)
        hat,_ = measure(Fixed(),4,[.001,1e6,0],[0,0,0])
        self.assertTrue(math.isclose(hat[0],4e-6/3,rel_tol=1e-6))

    def test_signed_measurement(self):
        # Feed x_A=z,x_B=2z,x_C=0 with z=-1,+1; V_AB=2,V_BC=8,V_CA=2.
        class Fixed:
            def __init__(self):
                self.samples = iter([-1,0,0,0,1,0,0,0])
            def gauss(self,mean,sigma):
                return next(self.samples)
        hat, pair = measure(Fixed(),2,[0,0,0],[1,2,0])
        self.assertEqual(pair,[2,8,2])
        self.assertEqual(hat,[-2,4,4])

    def test_null_and_invalid(self):
        cfg = dict(repeats=2,seed=1,lengths=[2],sigma=[0]*3,scenarios={"zero":[0]*3})
        self.assertEqual(experiment(cfg)["results"][0]["clocks"]["C"]["loss_delta_ci95"],[0,0])
        for key,value in (("lengths",[1]), ("sigma",[math.nan,0,0]),("sigma",[-1,0,0]),
                          ("scenarios",{}),("repeats",True)):
            with self.subTest(key=key),self.assertRaises(ValueError):
                validate({**cfg,key:value})


if __name__ == "__main__":
    unittest.main()

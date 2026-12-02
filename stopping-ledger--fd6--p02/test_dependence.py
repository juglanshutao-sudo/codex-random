from itertools import product
import unittest

from dependence import stress
from ledger import decisions, evaluate


class SerialDependenceTests(unittest.TestCase):
    def test_zero_correlation_matches_iid(self):
        looks = [5, 8, 10, 14]
        actual = stress(.3, 0, .05, looks)
        expected, _ = evaluate(.3, .05, looks)
        for method in ["cp", "mixture"]:
            self.assertAlmostEqual(actual[method + "_ever"], expected[method + "_ever"])

    def test_latent_path_enumeration(self):
        p, rho, alpha = .4, .7, .2
        looks = [3,5,8]
        exact = [0., 0.]
        for path in product((0,1), repeat=looks[-1]):
            mass = p if path[0] else 1-p
            for a,b in zip(path,path[1:]):
                q = (1-rho)*p + rho*a
                mass *= q if b else 1-q
            for i in (0,1):
                if any(decisions(n,p,alpha)[i][sum(path[:n])] for n in looks):
                    exact[i] += mass
        observed = stress(p,rho,alpha,looks)
        for i,method in enumerate(["cp","mixture"]):
            self.assertAlmostEqual(exact[i], observed[method+"_ever"])

    def test_near_zero_transition_is_feasible(self):
        self.assertGreaterEqual(stress(.03,-.03092783505154639,.05,[15])["cp_ever"],0.)
        with self.assertRaises(ValueError):
            stress(.03,-.0309278350515464,.05,[15])

    def test_rejects_impossible_transition_matrix(self):
        with self.assertRaises(ValueError): stress(.1,-1,.05,[3,8])

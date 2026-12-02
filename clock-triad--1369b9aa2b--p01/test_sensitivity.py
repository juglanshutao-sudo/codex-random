import math
import unittest

from run import experiment
from sensitivity import comparison, crossings, sweep


class ReferenceSensitivityTests(unittest.TestCase):
    def test_both_references_against_published_review(self):
        # Values independently derived in the literature review, rounded to 5 decimals.
        for loading, expected in [([0,0,0],(-8.59299,-.38854)),
                                  ([3,0,3],(69.38301,11.28683))]:
            for ref, delta in zip(("B","C"),expected):
                t = comparison([1,1.7,.8],loading,96,ref)
                self.assertAlmostEqual(t["hat_mse"]-t["base_mse"],delta,places=5)

    def test_same_records_and_period(self):
        bench = dict(seed=1,repeats=12,lengths=[17],sigma=[1,1.7,.8],
                     scenarios={"mix":[2,0,1]})
        plan = dict(n=17,sigma_B=[0,1.7],scenarios=["mix"])
        case = sweep(bench,plan)["results"][0]
        cell = next(c for c in case["cells"] if c["sigma_B"]==1.7 and c["reference"]=="B")
        orig = experiment(bench)["results"][0]["clocks"]["A"]
        self.assertEqual(cell["paired_delta"],orig["loss_delta"])
        self.assertEqual(cell["ci95"],orig["loss_delta_ci95"])

    def test_crossings_switch_sign(self):
        grid = [0,.5,1.7,3,6]
        for loading,ref,expected in [([0,0,0],"B",.26452),([0,0,0],"C",5.03955),
                                     ([3,0,3],"B",2.93341)]:
            (root,) = crossings([1,1.7,.8],loading,96,grid,ref)
            self.assertAlmostEqual(root,expected,places=5)
            signed = []
            for b in (root-.001,root+.001):
                t = comparison([1,b,.8],loading,96,ref)
                signed.append(t["hat_mse"]-t["base_mse"])
            self.assertLess(signed[0]*signed[1],0)
        self.assertEqual(crossings([1,1.7,.8],[3,0,3],96,grid,"C"),[])

    def test_invalid_grid(self):
        bench = dict(seed=1,repeats=2,lengths=[4],sigma=[1]*3,scenarios={"x":[0]*3})
        for grid in ([1,1],[-.1,1],[2,1],[0,math.inf],[]):
            with self.subTest(grid=grid),self.assertRaises(ValueError):
                sweep(bench,dict(n=4,sigma_B=grid,scenarios=["x"]))


if __name__ == "__main__":
    unittest.main()

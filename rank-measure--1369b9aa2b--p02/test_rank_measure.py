import unittest
import numpy as np
from rank_measure import plan, population, select, simulate

BASE = dict(k=4, budget=120, assay_cost=5, screen_cost=.25, repeats=2000, seed=136902,
            population={"kind": "uniform"}, shuffle_probability=.25)


class RankedMeasurementTests(unittest.TestCase):
    def test_private_groups(self):
        groups = np.array([[[[4,2,3], [10,20,30], [200,100,300]]]])
        self.assertEqual(select(groups, 0, np.random.default_rng(42)).tolist(), [[[2, 20, 300]]])

    def test_cost_counts(self):
        counts = plan(BASE)
        self.assertEqual((counts["rss_measured"], counts["rss_screened"], counts["srs_budget_measured"]), (20,80,24))
        self.assertEqual(plan(dict(BASE, k=1))["rss_screened"], 0)
        self.assertEqual(plan(dict(BASE, budget=12, assay_cost=".1", screen_cost=".05"))["rss_spend"], 12)

    def test_finite_ties(self):
        config = dict(BASE, k=2, population={"kind":"discrete", "values":[1,1,4]}, shuffle_probability=.5,
                      budget=2, assay_cost=1, screen_cost=0, repeats=16000)
        result, _ = simulate(config)
        est = result["ratios"]["equal_measure"]
        self.assertLess(abs(np.log(est["estimate"] / (17/18))), 4*est["log_se"])

    def test_invalid_and_reproducible(self):
        with self.assertRaises(ValueError): plan(dict(BASE, budget=2))
        with self.assertRaises(ValueError): population({"kind":"discrete","values":[1,1]})
        with self.assertRaises(ValueError): simulate(dict(BASE, shuffle_probability=2))
        self.assertTrue(np.array_equal(simulate(BASE)[1], simulate(BASE)[1]))


if __name__ == "__main__":
    unittest.main()

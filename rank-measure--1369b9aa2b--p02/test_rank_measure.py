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


class ProxyAndBudgetTests(unittest.TestCase):
    def test_exact_price_endpoints(self):
        from fractions import Fraction as F
        from budget import cost_boundary
        for price, expected_n, expected_ratio in ((.625,16,.99375),(.626,12,1.325)):
            report, _ = simulate(dict(BASE, screen_cost=price))
            self.assertEqual(report["counts"]["rss_measured"], expected_n)
            self.assertEqual(report["theoretical_equal_budget"], expected_ratio)
            interval = report["integer_budget_boundary"]["favorable_prices"]
            self.assertEqual((interval["max_fraction"], interval["max_inclusive"]), ("5/8", True))
        self.assertEqual(cost_boundary(2,F(6),F(1),F(1))["status"], "no_strict_advantage")

    def test_translation(self):
        for delta, offset in ((2,10**16),(4,2**54)):
            results = []
            for i in (0,offset):
                config = dict(BASE, population={"kind":"discrete","values":[i,i+delta]})
                s,v = simulate(config)
                results.append((s["ratios"], v - s["centered_truth_mean"]))
                self.assertEqual(s["truth_variance"], (delta/2)**2)
            self.assertEqual(results[0][0], results[1][0])
            np.testing.assert_array_equal(results[0][1], results[1][1])

    def test_tied_proxy_exhaustive(self):
        from itertools import product
        from fractions import Fraction as F
        from finite_frame import FiniteFrame
        from rank_measure import select_paired
        targets, keys = [2,6,17], [1,1,3]
        frame = FiniteFrame(targets, keys)
        k=3
        groups = list(product(range(3), repeat=k))
        rank_groups = [sorted(g, key=lambda i: keys[i]) for g in groups]
        mu = F(sum(targets),3)
        var = sum((x-mu)**2 for x in targets)/3
        expected = [sum((targets[g[j]] for g in rank_groups), F())/len(groups) for j in range(k)]
        for p in (F(0), F(1,2), F(1)):
            exact_ratio, metrics = frame.analyze(k, p)
            judge = [(1-p)*v+p*mu for v in expected]
            self.assertEqual(exact_ratio, 1-sum((v-mu)**2 for v in judge)/k/var)
            np.testing.assert_allclose(metrics["centered_rank_means"], [float(v-frame.origin) for v in judge])
        self.assertEqual(FiniteFrame(targets,[1,1,1]).analyze(k,0)[0],1)
        ids = np.array([[[[1,0,2],[1,0,2],[1,0,2]]]])
        selected = select_paired(ids, frame, 0, np.random.default_rng(14))
        np.testing.assert_array_equal(selected, [[[4,0,15]]])

    def test_exact_input_decimals(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        import json
        from rank_measure import load_config
        with TemporaryDirectory() as d:
            path = Path(d)/"input.json"
            text = json.dumps(dict(BASE,population={"kind":"discrete","values":["A","B"]}))
            path.write_text(text.replace('"A"','10000000000000000.125').replace('"B"','10000000000000000.375'))
            result, _ = simulate(load_config(path))
            self.assertEqual(result["truth_variance"], 0.015625)


if __name__ == "__main__":
    unittest.main()

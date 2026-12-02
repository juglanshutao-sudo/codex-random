import math
import unittest


class BinomialInference(unittest.TestCase):
    def test_exact_endpoints_for_one_and_all(self):
        from confidence import exact_binomial
        self.assertAlmostEqual(exact_binomial(0, 20)[1], 1-.025**(1/20))
        self.assertEqual(exact_binomial(0, 20)[0], 0)
        self.assertAlmostEqual(exact_binomial(20, 20)[0], .025**(1/20))
        k, n = 6, 20
        low, high = exact_binomial(k, n)
        self.assertAlmostEqual(sum(math.comb(n,i)*low**i*(1-low)**(n-i) for i in range(k,n+1)), .025)
        self.assertAlmostEqual(sum(math.comb(n,i)*high**i*(1-high)**(n-i) for i in range(k+1)), .025)

    def test_rare_case_and_empty_model(self):
        from spheres import inference_intervals
        rare = inference_intervals(1, 800, 1, 2)
        self.assertGreater(rare["wilson95"]["fraction"][0], .0001)
        self.assertLess(rare["clopper_pearson95"]["fraction"][0], .0001)
        incompatible = inference_intervals(200, 200, 1, 1.000001)
        for result in incompatible.values():
            self.assertEqual(result["status"], "empty_model_intersection")
            self.assertIsNone(result["fraction"])
            self.assertGreater(result["observed_q_interval"][0], result["maximum_model_q"])

    def test_coverage_comparison(self):
        from exact_risk import benchmark
        row = benchmark(2, .0001, 800)
        self.assertAlmostEqual(row["wilson_coverage"], .87060909, places=7)
        self.assertGreaterEqual(row["exact_coverage"], .95)
        row = benchmark(1.5, .25, 800)
        self.assertAlmostEqual(row["rmse_ratio"], 1.12690, places=5)

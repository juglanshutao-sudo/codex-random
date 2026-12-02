import unittest
from experiment import truth, paired_shifts
from population import population_curve


class OracleChecks(unittest.TestCase):
    def test_equal_retention_and_standardization(self):
        for regime in ("independent", "fragile_early", "durable_early"):
            rows = list(population_curve(regime))
            for row in rows:
                self.assertAlmostEqual(row["class_standardized"], truth(row["horizon"]))
                if regime == "independent" or row["horizon"] <= 4:
                    self.assertEqual(row["limiting_bias"], 0.0)
            if regime == "fragile_early":
                self.assertAlmostEqual(rows[-1]["limiting_bias"], 0.4108099744)
            elif regime == "durable_early":
                self.assertAlmostEqual(rows[-1]["limiting_bias"], -0.7659943561)

    def test_pairing_uses_seed_identity_and_available_pairs(self):
        rows = [dict(n=6, horizon=8, regime=regime, seed=seed, km=value)
                for regime, seed, value in [("independent", 2, 3), ("independent", 1, 9),
                                            ("fragile_early", 1, 10), ("fragile_early", 2, 4),
                                            ("independent", 3, None), ("fragile_early", 3, 2)]]
        result = list(paired_shifts(rows))[0]
        self.assertEqual((result["defined_pairs"], result["shift"], result["paired_mcse"]), (2,1,0))

import unittest
from math import exp
from itertools import islice

from bench import cell_rows, outcomes
from model import Case, Sample, design, integrate, score, simulate


class RecoveryExperiment(unittest.TestCase):
    def setUp(self):
        self.case = Case(.92, 175, 16, 420, None)

    def test_open_loop_analytic_until_end_of_impossible_plain_hold(self):
        for s in islice(simulate(self.case, "plain"), self.case.hold):
            expected = 23 + 46 * (1 - exp(-max(0, s.time_s - 16) / 175))
            self.assertAlmostEqual(s.true_c, expected, places=11)
            self.assertEqual(s.limited_pct, 50)
            self.assertEqual(s.delayed_pct, 0 if s.time_s < 16 else 50)

    def test_integral_rules_upper_lower_and_inward(self):
        self.assertEqual(integrate("conditional", 0, 2, 51, 50, 45), 0)
        self.assertEqual(integrate("conditional", 0, -2, -1, 0, 45), 0)
        self.assertAlmostEqual(integrate("conditional", 60, -2, 52, 50, 45), 59.93)
        self.assertAlmostEqual(integrate("tracking", 20, 2, 70, 50, 10), 18.07)
        self.assertAlmostEqual(integrate("plain", 20, 2, 70, 50, 10), 20.07)

    def test_switch_integrator_and_delayed_power_alignment(self):
        plain = list(simulate(self.case, "plain"))
        expected = sum(.035 * (80 - r.true_c) for r in plain[:420])
        self.assertAlmostEqual(plain[420].integral_pct, expected)
        self.assertEqual(plain[419].target_c, 80)
        self.assertEqual(plain[420].target_c, 45)
        self.assertEqual([s.delayed_pct for s in plain[16:]], [s.limited_pct for s in plain[:-16]])

    def test_score_timing_and_censoring(self):
        case = Case(.72, 120, 0, 5, None)
        def samples(tail):
            for t in range(605):
                temp = 45 if t >= 605 - tail else 44
                limited = 50 if t < 9 else 49
                yield Sample(t, 45, temp, temp, t, limited, limited, limited)
        for tail, expected in [(29, None), (30, 570), (600, 0)]:
            stats = score(case, samples(tail))
            self.assertEqual(stats["iae_c_s"], 600 - tail)
            self.assertEqual(stats["release_s"], 4)
            self.assertEqual(stats["settled_s"], expected)
            self.assertEqual(stats["travel_pct"], 1)
            self.assertEqual(stats["switch_integral_pct"], 5)

    def test_grid_and_deterministic_noise(self):
        cases = design()
        self.assertEqual(len({c.id for c in cases}), 128)
        self.assertTrue(all(45 < 23 + 50 * c.gain < 80 for c in cases))
        noisy = Case(.92, 175, 16, 30, 7)
        a = list(simulate(noisy, "tracking"))
        self.assertEqual(a, list(simulate(noisy, "tracking")))
        self.assertTrue(all(s.measured_c * 4 % 1 == 0 for s in a))
        other = list(simulate(Case(.92, 175, 16, 30, 29), "tracking"))
        self.assertNotEqual(a, other)

    def test_full_sweep_adds_no_brief_cases_to_threshold(self):
        rows = [r for case in design() for r in cell_rows(case)]
        self.assertEqual(len(rows), 384)
        for r in rows:
            if r["strategy"] == "tracking":
                r["gain_vs_plain"] = 0.20 if r["group"] == "long" else -0.80
        report = outcomes(rows)
        self.assertEqual(report["long"]["at_least_20pct"], 64)
        self.assertTrue(report["h1_supported"])
        for r in [r for r in rows if r["strategy"] == "tracking" and r["group"] == "long"][:7]:
            r["gain_vs_plain"] = .19
        self.assertFalse(outcomes(rows)["h1_supported"])


if __name__ == "__main__":
    unittest.main()

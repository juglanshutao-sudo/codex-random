from fractions import Fraction as F
import unittest

from test_alarm import CONFIG, exhaustive
from alarm import Rule, read_design
from sensitivity import Mixture, evaluate_mix, experiment, match


class SensitivityTests(unittest.TestCase):
    def test_mixture_matches_weighted_path_enumeration(self):
        d = read_design(CONFIG)
        d.horizon, d.start, d.ps, d.lengths = 6, 3, [F(2, 3)], [3]
        d.p0 = F(1, 4)
        budgets = [F(3, 20)]
        policies, output, _ = experiment(d, budgets)
        for row in policies:
            family = row["family"]
            scenarios = [r for r in output if r["comparison"] == row["comparison"] and r["family"] == family]
            self.assertEqual(len(scenarios), 1)
            out = scenarios[0]
            weights = [1-row["sensitive_share"], row["sensitive_share"]]
            thresholds = [row["conservative"], row["sensitive"]]
            null_risk = early = window = late = no_alarm = F(0)
            for h, w in zip(thresholds, weights):
                self.assertIsInstance(h, int)
                rule = Rule(family, h, 2, 1)
                null_risk += w * (1-exhaustive(rule, [d.p0]*6)[0])
                masses = exhaustive(rule, [d.p0]*2 + [d.ps[0]]*3 + [d.p0])
                early += w * sum(masses[1:3])
                window += w * sum(masses[3:6])
                late += w * masses[6]
                no_alarm += w * masses[0]
            self.assertEqual(row["realized_null_fa"], null_risk)
            if row["comparison"] != "deterministic_cap":
                self.assertEqual(null_risk, row["target"])
            self.assertEqual([out[k] for k in ("early", "window", "late", "no_alarm")],
                             [early, window, late, no_alarm])
            self.assertEqual(out["conditional"], window/(1-early))
            self.assertEqual(out["miss_conditional"], (late+no_alarm)/(1-early))

    def test_zero_survival_component_and_unattainable_target(self):
        a, b = Rule("run", 2, 1, 1), Rule("run", 1, 1, 1)
        fields = ("early", "entered", "window", "late", "no_alarm")
        vals = {a: dict(zip(fields, map(F, (0,1,1,0,0)))),
                b: dict(zip(fields, map(F, (1,0,0,0,0))))}
        self.assertEqual(evaluate_mix(Mixture(a, b, F(1,2)), vals)["conditional"], 1)
        self.assertIsNone(evaluate_mix(Mixture(a, b, F(1)), vals)["conditional"])
        self.assertIsNone(match([b, a], {b:F(3,4), a:F(1,4)}, F(1)))
        self.assertEqual(match([b, a], {b:F(3,4), a:F(1,4)}, F(3,4)).conservative, b)

    def test_registered_case_and_posthoc_reversals(self):
        d = read_design(CONFIG)
        d.ps, d.lengths = [F(2,5), F(9,10)], [3,12]
        policies, _, cmp = experiment(d, [F(1,25), F(1,20), F(1)])
        attainable = [r for r in policies if r["comparison"] == "match_budget" and r["budget"] == 1]
        self.assertTrue(all(r["status"] == "unattainable" for r in attainable))
        for row in cmp:
            p, n, budget, mode = (row[k] for k in ("p","length","budget","comparison"))
            if budget == 1 and mode == "match_budget":
                self.assertEqual(row["higher"], "undefined")
            if p == F(9,10) and n == 3 and budget < 1:
                self.assertEqual(row["higher"], "cusum" if mode == "deterministic_cap" and budget == F(1,20) else "run")
            if p == F(2,5) and n == 12 and budget < 1:
                self.assertEqual(row["higher"], "cusum")

import unittest
from collections import Counter
from experiment import workloads
from orbit import run
from sensitivity import analyze


class SensitivityTests(unittest.TestCase):
    def test_frozen_mixed_reference(self):
        pairs = workloads()["mixed"]
        qs = [dict(base=10, num=a, den=q) for a, q in pairs]
        s = analyze(qs, "shared", "unit", [1, 4, 16])
        states = s["given"]["weights"]
        self.assertEqual([states[w]["sign_reversals"] for w in (1,4,16)], [[7], [8], []])
        self.assertEqual([states[w]["delta"][-1] for w in (1,4,16)], [-1492, -1123, 353])
        self.assertEqual(s["reversed"]["weights"][1]["sign_reversals"], [])
        self.assertEqual(s["given"]["prefixes"][-1]["equal_at"], "1615/123")

    def test_audit_against_raw_rows(self):
        qs = [dict(base=10, num=a, den=q) for a, q in [(1, 1), (1, 3), (2, 6), (1, 37)]]
        for policy in ("shared", "none"):
            for model in ("unit", "halvings"):
                both = analyze(qs, policy, model, [7])
                for order, seq in (("given", qs), ("reversed", qs[::-1])):
                    rows = run(seq, policy, model)["rows"]
                    expected = []
                    total = 0
                    for row in rows:
                        for arm, sign in (("order", 1), ("walk", -1)):
                            total += sign * sum((7 if k=="trial_mod" else 1)*v
                                                for k,v in row["cost"][arm].items())
                        expected.append(total)
                    s = both[order]
                    self.assertEqual(s["weights"][7]["delta"], expected)
                    self.assertEqual(sum(x["count"] for x in s["group_totals"].values()), len(rows))
                    for arm in ("order", "walk"):
                        grouped = sum((x[arm] for x in s["group_totals"].values()), Counter())
                        self.assertEqual(grouped, sum((r["cost"][arm] for r in rows), Counter()))

    def test_validation(self):
        with self.assertRaises(ValueError):
            analyze([], 'none', 'unit', [1])
        with self.assertRaises(ValueError):
            analyze([{}], 'none', 'unit', [0])

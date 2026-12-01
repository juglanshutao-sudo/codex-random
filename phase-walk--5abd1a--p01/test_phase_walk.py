import itertools
import random
import unittest
import subprocess
import sys
import json
import math
from math import sqrt

from phase_walk import Condition, conditions, design_risk, mean, sample_sites


class DesignTests(unittest.TestCase):
    def test_against_exhaustive_different_designs(self):
        values = [2, 11, -3, 17, 4, 10]
        n = 3
        risk, _ = design_risk(values, n)
        samples = {
            "systematic": [(0, 2, 4), (1, 3, 5)],
            "stratified": itertools.product((0, 1), (2, 3), (4, 5)),
            "srs": itertools.combinations(range(6), n),
        }
        for design, draws in samples.items():
            estimates = [sum(values[i] for i in draw) / n for draw in draws]
            expected_truth = sum(values) / len(values)
            self.assertAlmostEqual(mean(estimates), expected_truth)
            rmse = sqrt(sum((x - expected_truth)**2 for x in estimates) / len(estimates))
            self.assertAlmostEqual(getattr(risk, design), rmse)

    def test_constant_and_census(self):
        for values, n in [([3], 1), ([3] * 12, 4), (list(range(12)), 12)]:
            risk, _ = design_risk(values, n)
            self.assertEqual((risk.stratified, risk.systematic, risk.srs), (0, 0, 0))

    def test_budget_and_determinism(self):
        for name in ("systematic", "stratified", "srs"):
            for seed in range(64):
                a = sample_sites(32, 8, name, random.Random(seed))
                self.assertEqual(a, sorted(set(a)))
                self.assertEqual(len(a), 8)
                self.assertTrue(0 <= a[0] <= a[-1] < 32)
                if name != "srs":
                    self.assertEqual([i // 4 for i in a], list(range(8)))
                if name == "systematic":
                    self.assertEqual(len({i % 4 for i in a}), 1)
                self.assertEqual(a, sample_sites(32, 8, name, random.Random(seed)))

    def test_invalid_budget(self):
        for n in (0, -1, 3, 513):
            with self.assertRaises(ValueError):
                design_risk([0.0] * 512, n)

    def test_large_finite_and_nonfinite_cli(self):
        for flag in ("--detuning", "--jitter", "--phase"):
            result = subprocess.run(
                [sys.executable, "phase_walk.py", "replay", flag, "1e308"],
                text=True, capture_output=True, check=True,
            )
            row = json.loads(result.stdout)
            self.assertTrue(math.isfinite(row["estimate"]))
            if flag != "--jitter":
                baseline = Condition(32, 0, 0, 0, 11).population()
                self.assertEqual([s["value"] for s in row["sites"]],
                                 [baseline[s["index"]] for s in row["sites"]])
        for phase in (2**53, -2**52 + 0.5):
            wrapped = phase % 1
            first = Condition(32, 0, phase, 0, 11).population()
            second = Condition(32, 0, wrapped, 0, 11).population()
            self.assertEqual(first, second)
        bad = subprocess.run([sys.executable, "phase_walk.py", "replay", "--phase", "inf"],
                             text=True, capture_output=True)
        self.assertEqual(bad.returncode, 2)
        self.assertNotIn("Traceback", bad.stderr)

    def test_matrix_and_jitter(self):
        self.assertEqual(len(set(conditions())), 567)
        self.assertEqual(Condition(32, 0, .25, 0, 11).population(),
                         Condition(32, 0, .25, 0, 41).population())
        self.assertNotEqual(Condition(32, 0, .25, .125, 11).population(),
                            Condition(32, 0, .25, .125, 41).population())


if __name__ == "__main__":
    unittest.main()

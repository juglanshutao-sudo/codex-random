import math
import unittest

from study import CONDITIONS, evaluate, window_sweep


class StudyTests(unittest.TestCase):
    def test_fixed_clock_window_and_crossover(self):
        for row in window_sweep():
            shift = row["shift_s"]
            self.assertEqual(3, row["span_s"])
            self.assertAlmostEqual(shift/2, row["equal_linear_s"])
            self.assertAlmostEqual(0, row["clock_linear_s"])
            self.assertAlmostEqual(0.25 + shift**2/20, row["clock_var_factor"])
            if shift:
                self.assertAlmostEqual(1/math.sqrt(5), row["crossover_slope_at_sigma1_uv_s"])
            else:
                self.assertIsNone(row["crossover_slope_at_sigma1_uv_s"])

    def test_example_trace_uses_same_innovations_for_all_methods(self):
        bank = [(2, 3, 5, 7), (-1, 0, -1, 0)]
        cond = ("trace", (0,1,2,4), 1, 0, 1)
        rows, samples = evaluate(cond, bank)
        self.assertEqual(3, len(rows))
        for sample in samples:
            i, j = sample["replicate"]-1, sample["point"]-1
            noiseless = 10*sample["sign"]+12+sample["time_s"]
            self.assertEqual(bank[i][j], sample["reading_uv"]-noiseless)
            self.assertEqual(sample["weight"]*sample["reading_uv"], sample["contribution_uv"])

    def test_exact_scenario_correction_fails_on_curvature(self):
        bank = [[0]*4]
        cond = next(c for c in CONDITIONS if c[0] == "late_curve_exact")
        rows, _ = evaluate(cond, bank)
        actual = {r["method"]: r["sample_bias_uv"] for r in rows}
        for method, expected in [("two_AB", -3.25), ("ABBA", 2.75), ("ABBA_clock", 30/17)]:
            self.assertAlmostEqual(expected, actual[method])

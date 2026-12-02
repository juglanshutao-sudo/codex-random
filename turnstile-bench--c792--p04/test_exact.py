from fractions import Fraction as F
import unittest

from exact import certificate, potentials, work_oracle
from model import Graph, Walk, fixtures


class FiniteWorkTests(unittest.TestCase):
    def test_empty_budget(self):
        row = work_oracle(fixtures()["gate"], 0)
        self.assertEqual(row["zero_probability"], "1")
        self.assertIsNone(row["conditional_mse"])
        self.assertIsNone(row["rmse_decimal"])

    def test_one_edge_binomial(self):
        row = work_oracle(fixtures()["clustered"], 8)
        self.assertEqual(row["conditional_mse"], "1/32")
        self.assertEqual(row["conditional_bias"], "0")
        self.assertEqual(row["completion_distribution"], {8: "1"})

    def test_gate_against_analytic_and_reviewers_population_results(self):
        row = work_oracle(fixtures()["gate"], 16)
        self.assertEqual(F(row["zero_probability"]), F(1,2) * F(63,64)**15)
        self.assertEqual(sum(map(F, row["completion_distribution"].values())), 1)
        self.assertAlmostEqual(row["bias_decimal"], -.32617501792232145)
        self.assertAlmostEqual(row["rmse_decimal"], .44685807675244915)


class DiscrepancyTests(unittest.TestCase):
    def test_order_changes_bound_on_same_kernel(self):
        grouped = certificate(fixtures()["clustered"], 64)
        alternate = certificate(fixtures()["alternating"], 64)
        for row, limit in ((grouped, "16"), (alternate, "1/2")):
            self.assertEqual(row["all_phase_count_bound"], limit)
            self.assertEqual(row["sampled_max_count_error"], limit)
            self.assertEqual(row["order_free_count_bound"], "16")
            self.assertEqual(row["checked_completions"], 4096)

    def test_transient_boundary_term_is_necessary_before_absorption(self):
        g = Graph("two", "S", {"S": ("U", "L"), "U": ("R", "S")})
        scale, h, prefixes, _ = potentials(g)
        w = Walk(g, "rotor-zero", 0)
        self.assertEqual(w.step(), "U")
        self.assertEqual((w.right, w.chips), (0, 0))
        self.assertNotEqual(h["U"] - h["S"], 0)
        change = sum(a[w.cursor[v]] for v, a in prefixes.items())
        self.assertEqual(change, h["U"] - h["S"])
        self.assertEqual(scale, 3)

    def test_degenerate_boundary(self):
        g = Graph("left", "s", {"s": ("s", "L")})
        r = certificate(g, 5)
        self.assertEqual(r["all_phase_count_bound"], "0")
        self.assertEqual(r["sampled_max_count_error"], "0")

import math
import subprocess
import sys
import tempfile
from pathlib import Path
import unittest

from almanac import audit, boundary_sensitivity, coverage_matches, describe, sweep
from dynamics import Case, localized, projected
from oracle import Oracle


class ImpactTests(unittest.TestCase):
    def test_hand_computed_dyadic_impacts(self):
        case = Case(1, 2, .5, .09)
        oracle = Oracle(1, 2, .5)
        for i, time in enumerate((1, 2, 2.5, 2.75), 1):
            self.assertEqual(oracle.hit(i), (time, 2 * (1 / 4)**i))
            self.assertEqual(localized(case).hits[i-1].t, time)
        self.assertEqual(localized(case).rest_time, 3)
        self.assertEqual(oracle.rest(), 3)

    def test_first_projected_energy_matches_grid_delay(self):
        for step in (.31, .13, .06, .027):
            case = Case(.5, 1, .85, step)
            first = projected(case).hits[0]
            n = math.ceil(1 / step)
            self.assertAlmostEqual(first.t, n * step)
            self.assertAlmostEqual(first.after ** 2 / 2, .5 * (.85 * n * step)**2)
            self.assertGreater(first.penetration, 0)

    def test_no_duplicate_impacts_for_inelastic_drop(self):
        for solver in (localized, projected):
            run = solver(Case(1, 2, 0, .3))
            self.assertEqual(len(run.hits), 1)
            self.assertEqual((run.final_height, run.final_velocity), (0, 0))

    def test_elastic_control_and_tail_semantics(self):
        for solver in (localized, projected):
            run = solver(Case(1, 2, 1, .25))
            self.assertIsNone(run.rest_time)
            self.assertEqual([h.t for h in run.hits], list(range(1, 16, 2)))
        run = localized(Case(1, 2, .85, .25))
        self.assertLess(run.tail_start, run.rest_time)
        self.assertEqual((run.final_height, run.final_velocity), (0, 0))

    def test_scale_similarity(self):
        for solver in (localized, projected):
            first = solver(Case(.5, 1, .85, .13))
            scaled = solver(Case(2, 4, .85, .13))
            self.assertEqual(len(first.hits), len(scaled.hits))
            for a, b in zip(first.hits, scaled.hits):
                self.assertAlmostEqual(a.t, b.t)
                self.assertAlmostEqual(a.after * 4, b.after)

    def test_invalid_parameters(self):
        for args in ((0, 2, .85, .25), (1, -2, 1, .25), (1, 2, 1.01, .25),
                     (1, 2, 0, math.inf), (1, 2, .5, 1e-12)):
            with self.assertRaises(ValueError):
                Case(*args)

    def test_preregistered_audit_rejects_tampered_time(self):
        rows = [r for label, case in sweep() for r in describe(label, case)[0]]
        self.assertTrue(all(audit(rows).values()))
        rows[0]["max8_time_error_t0"] = .001
        self.assertFalse(audit(rows)["all_localized_first_eight"])


class ReviewRegressions(unittest.TestCase):
    def test_grid_coverage_is_exact(self):
        rows = [r for label, case in sweep() for r in describe(label, case)[0]]
        self.assertTrue(coverage_matches(rows))
        for mutation in (rows[2:], rows + [rows[0]], [dict(rows[0], method="projected")] + rows[1:],
                         [dict(rows[0], dt_s=42)] + rows[1:], [dict(rows[0], case="other")] + rows[1:]):
            self.assertFalse(audit(mutation)["registered_case_method_coverage"])

    def test_decimal_alignment_sensitivity(self):
        by_step = {r["dt_s"]: r for r in boundary_sensitivity()}
        self.assertEqual(by_step[.05]["decimal_grid_end_s"], 1)
        self.assertGreater(by_step[.05]["binary_height_at_that_endpoint_m"], 0)
        self.assertAlmostEqual(by_step[.05]["measured_hit_s"], 1.05)
        self.assertEqual(by_step[.1]["measured_hit_s"], 1)

    def test_extreme_gravity(self):
        rows, events = describe("finite", Case(.001, 1e308, .5, 1e-156))
        self.assertEqual(rows[0]["hits"], 42)
        self.assertLess(rows[0]["max8_time_error_t0"], 1e-12)
        self.assertLess(rows[0]["max8_energy_error_e0"], 1e-12)
        self.assertGreater(rows[1]["hits"], 0)
        self.assertTrue(all(math.isfinite(r["balance_error_e0"]) for r in events))

    def test_range_diagnostic_through_cli(self):
        with tempfile.TemporaryDirectory() as out:
            result = subprocess.run([sys.executable, str(Path(__file__).resolve().parents[1] / "almanac.py"),
                                     "case", "--height", "1e308", "--gravity", "1e308", "--step", "1",
                                     "--restitution", ".5", "--out", out], capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn("floating-point range", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_held_out_work_loss_budget(self):
        rows, events = describe("held_out", Case(.5, 1., .75, .7))
        first = next(r for r in events if r["method"] == "projected")
        self.assertAlmostEqual(first["projection_work_j"], .48)
        self.assertAlmostEqual(first["restitution_loss_j"], (1-.75**2) * 1.4**2/2)
        self.assertAlmostEqual(first["energy_j"], .75**2*(.5+.48))
        for row in rows:
            self.assertLess(abs(row["run_balance_error_e0"]), 1e-12)
        self.assertGreater(rows[0]["remaining_tail_loss_j"], 0.)
        self.assertGreater(rows[1]["post_rest_projection_work_j"], 0.)


if __name__ == '__main__':
    unittest.main()

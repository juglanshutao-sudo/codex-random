import unittest

from ledger import Case, analyze, physical_solution


class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.case = Case("unequal", (0, .25, 1), (0, .25, 1), (1, 9), (1, 0))

    def test_center_values_and_flux_of_a_two_layer_wall(self):
        # Entire wall R=1/4+(3/4)/9=1/3. The centers are 1/8 and 5/8.
        flux, temps = physical_solution(self.case)
        self.assertAlmostEqual(flux, 3)
        self.assertEqual(tuple(round(t, 5) for t in temps), (.625, .125))
        result = analyze(self.case, "harmonic")
        for q in result.fluxes:
            self.assertAlmostEqual(q, 3)
        self.assertLess(result.row["center_error"], 1e-12)

    def test_asymmetric_grid_exposes_weighting(self):
        for method in ("arithmetic", "unweighted"):
            with self.subTest(method=method):
                self.assertGreater(abs(analyze(self.case, method).row["flux_ratio"]-1), .01)
        row = analyze(self.case, "arithmetic").row
        self.assertAlmostEqual(row["flux_ratio"]-1, row["predicted_excess"])

    def test_barrier_missed_and_recovered(self):
        case = Case("buried", tuple(i/16 for i in range(17)),
                    (0, .5, 65/128, 1), (1, .001, 1), (1, 0))
        self.assertAlmostEqual(analyze(case, "harmonic").row["flux_ratio"], 1127/128)
        self.assertAlmostEqual(analyze(case, "segments").row["flux_ratio"], 1)

    def test_single_cell_with_reversed_boundaries(self):
        case = Case("single", (0, 1), (0, 1), (2,), (0, 1))
        result = analyze(case, "harmonic")
        self.assertEqual(result.fluxes, [-2, -2])
        self.assertEqual(result.temperatures, [.5])

    def test_arithmetic_loss_is_scale_invariant(self):
        for scale in (1e-150, 1, 1e150):
            with self.subTest(scale=scale):
                case = Case("scaled", (0,.5,1), (0,.5,1), (scale,2*scale), (1,0))
                row = analyze(case, "arithmetic").row
                self.assertAlmostEqual(row["predicted_excess"], 1/17)
                self.assertAlmostEqual(row["flux_ratio"], 18/17)

    def test_large_contrast_reports_flux_recovery_conditioning(self):
        case = Case("high-k", tuple(i/8 for i in range(9)), (0,.5,1), (1e14,1), (1,0))
        row = analyze(case, "harmonic").row
        self.assertAlmostEqual(row["network_flux"], 2/(1+1e-14))
        self.assertTrue(row["recovery_warning"])
        self.assertGreater(row["recovery_discrepancy"], 1e-3)

    def test_model_rejects_invalid_input(self):
        for cells, layers, k, bc in [
            ((0, 0, 1), (0, 1), (1,), (1, 0)),
            ((0, 1), (0, 2), (1,), (1, 0)),
            ((0, 1), (0, 1), (float("nan"),), (1, 0)),
            ((0, 1), (0, 1), (-1,), (1, 0)),
            ((0, 1), (0, 1), (1,), (0, 0)),
        ]:
            with self.subTest(k=k, cells=cells, bc=bc):
                with self.assertRaises(ValueError):
                    Case("bad", cells, layers, k, bc)


if __name__ == "__main__":
    unittest.main()

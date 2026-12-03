import math
import unittest
from decimal import Decimal as D

from mesh import cell_effectiveness
from capacity import evaluate, grid, observations, reference, summarize, thermal


class Counterflow(unittest.TestCase):
    def test_equal_and_one_sided(self):
        for n in (0., .1, 1., 10., 100.):
            self.assertEqual(evaluate(n, 1.)["stable"], n / (1+n))
            self.assertAlmostEqual(evaluate(n, 0.)["stable"], -math.expm1(-n), places=15)
            self.assertEqual(evaluate(0., .5)["stable"], 0.)
        self.assertIsNone(thermal(.5, 0.)["energy_residual_W"])

    def test_nontrivial_analytic_point(self):
        # e^-NTU(1-Cr) = 1/2, hence epsilon = (1/2)/(3/4) = 2/3.
        self.assertAlmostEqual(evaluate(2*math.log(2), .5)["stable"], 2/3, places=15)
        t = thermal(2/3, .5)
        self.assertEqual((t["hot_out_C"], t["cold_out_C"], t["duty_W"]), (40., 40., 60000.))
        self.assertEqual(t["energy_residual_W"], 0.)

    def test_binary_input_and_neighbors(self):
        near = math.nextafter(1., 0.)
        self.assertEqual(1-near, 2**-53)
        self.assertNotEqual(D.from_float(.1), D(".1"))
        for n in (.1, 1., 10.):
            self.assertLess(abs(reference(n, near, 80)-reference(n, near, 120)), D("1e-79"))
            self.assertLess(abs(evaluate(n, near)["stable"]-float(reference(n, near))), 3e-16)

    def test_extreme_inputs(self):
        tiny = math.ulp(0.)
        for c in (0., .5, math.nextafter(1., 0.), 1.):
            self.assertEqual(evaluate(tiny, c)["stable"], tiny)
            self.assertEqual(float(reference(tiny, c)), tiny)
            self.assertEqual(evaluate(1e308, c)["stable"], 1.)
        for n,c in ((-1.,0.), (1.,-1.), (1.,1.1), (math.inf,1.), (1.,math.nan)):
            with self.assertRaises(ValueError):
                evaluate(n,c)

    def test_lost_outlet_temperature_and_neighbor_duty(self):
        row = next(r for r in observations(1., 1e-18) if r["method"] == "stable")
        self.assertTrue(row["cold_change_lost"])
        self.assertFalse(row["hot_change_lost"])
        self.assertEqual(row["cold_out_C"], 20.)
        self.assertAlmostEqual(row["cold_rise_K"]/1e-17, 3.79272335297135)
        self.assertAlmostEqual(row["energy_residual_W"], row["duty_W"])
        rows = list(grid())
        summary = summarize(rows)["methods"]["direct"]
        self.assertEqual(summary["worst"]["group"], "primary")
        self.assertEqual(summary["all_worst"], summary["boundary_worst"])
        neighbor = summary["all_worst"]
        self.assertEqual((neighbor["group"], neighbor["duty_W"], neighbor["energy_residual_W"]),
                         ("last_float", 0., 0.))
        self.assertEqual(D(neighbor["rel_error"]), 1)
        self.assertAlmostEqual(neighbor["reference_duty_W"], 20769.23076923077)
        self.assertAlmostEqual(evaluate(.3, 1.)["direct"], .3/1.3)

    def test_independent_cell_refinement(self):
        n, c = 3., .35
        ref = float(reference(n, c))
        errors = [abs(cell_effectiveness(n,c,m)-ref) for m in (16,64,256,1024)]
        for old, new in zip(errors, errors[1:]):
            self.assertTrue(15 < old/new < 17)
        near = math.nextafter(1., 0.)
        self.assertAlmostEqual(cell_effectiveness(.3,near,64), 3/13, places=15)
        self.assertGreater(cell_effectiveness(.3, near, 64) - evaluate(.3, near)["direct"], .23)
        with self.assertRaises(ValueError):
            cell_effectiveness(10., 0., 1)

    def test_experiment_endpoints(self):
        rows = list(grid())
        s = summarize(rows)
        self.assertEqual((s["primary_points"], s["total_rows"]), (245,1052))
        self.assertTrue(s["direct_above_1e-4"] and s["stable_below_1e-14"])
        self.assertTrue(all(r["rel_error"] is None for r in observations(0.,1.)))
        self.assertTrue(all(0 <= r["epsilon"] <= 1 for r in rows if r["method"] == "stable"))


if __name__ == "__main__":
    unittest.main()

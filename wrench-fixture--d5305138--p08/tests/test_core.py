import unittest
from wrench_fixture.model import Design
from wrench_fixture.solver import solve, ray_capacity, robust_box, force_closure, force_domain
from wrench_fixture.verify import verify_witness


def opposed():
    return Design.from_dict({
        "schema_version": 1, "name": "Analytic opposed jaws",
        "units": {"position": "m", "force": "N", "moment": "N*m"},
        "contacts": [
            {"id": "left", "position": [-.05, 0], "normal": [1, 0], "mu": .5, "normal_cap": 40},
            {"id": "right", "position": [.05, 0], "normal": [-1, 0], "mu": .5, "normal_cap": 40}],
        "load_cases": [{"id": "lift", "wrench": [0, -20, 0], "tolerance": [0, 2, .1]}]})


class AnalyticMechanics(unittest.TestCase):
    def test_vertical_optimum(self):
        result = solve(opposed(), [0, -20, 0])
        self.assertEqual(result["status"], "feasible")
        self.assertAlmostEqual(result["total_normal_n"], 40, places=7)
        self.assertTrue(result["verification"]["passed"])
        self.assertAlmostEqual(result["contacts"][0]["force_n"][1], 10, places=7)
        self.assertAlmostEqual(ray_capacity(opposed(), [0, -20, 0])["factor"], 2, places=7)

    def test_positive_external_torque(self):
        result = solve(opposed(), [0, 0, 1])
        self.assertEqual(result["status"], "feasible")
        self.assertAlmostEqual(result["contacts"][0]["force_n"][1], 10, places=7)
        self.assertAlmostEqual(result["contacts"][1]["force_n"][1], -10, places=7)

    def test_total_friction_heuristic_counterexample(self):
        result = solve(opposed(), [0, -30, .8])
        self.assertEqual(result["status"], "infeasible_certified")
        self.assertEqual(result["limitation"], "normal_cap_limited")
        self.assertTrue(verify_witness(opposed(), [0, -30, .8], result["witness"])["passed"])
        self.assertTrue(force_closure(opposed())["force_closure"])

    def test_exact_box_margin(self):
        result = robust_box(opposed(), [0, -20, 0], [0, 2, .1])
        self.assertTrue(result["requested_box_feasible"])
        self.assertAlmostEqual(result["scale_margin"], 5, places=6)
        self.assertTrue(result["margin_verified"])

    def test_known_force_slice(self):
        result = force_domain(opposed(), 0, 24)
        self.assertEqual(result["status"], "feasible")
        for point in result["vertices"]:
            self.assertLessEqual(abs(point[0]) + abs(point[1]), 40 + 1e-6)
        self.assertAlmostEqual(result["area_n2"], 3200, places=5)


if __name__ == "__main__":
    unittest.main()

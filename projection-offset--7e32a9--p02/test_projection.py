from fractions import Fraction
import json
import math
import subprocess
import sys
import unittest

from projection import Halfspace, compare, exact_point, experiment, project


class ProjectionTests(unittest.TestCase):
    def setUp(self):
        self.constraints = [Halfspace(-1, 0, 0), Halfspace(-1, -1, 0)]

    def test_feasibility_is_distinct_from_nearest(self):
        target = (-2, -1)
        self.assertEqual(exact_point(target, self.constraints), (0, 0))
        plain = project(target, self.constraints, "cyclic")
        corrected = project(target, self.constraints, "dykstra")
        self.assertLess(math.dist(plain["point"], (0.5, -0.5)), 1e-12)
        self.assertLess(math.hypot(*corrected["point"]), 1e-6)
        self.assertLess(abs(corrected["trace"][-1]["surrogate_objective_minus_dual"]), 1e-8)

    def test_near_contradiction_is_not_reference_feasible(self):
        for gap in (5e-11, 5e-9):
            with self.subTest(gap=gap):
                report = compare((0, 0), [Halfspace(1, 0, 0), Halfspace(-1, 0, -gap)])
                self.assertIsNone(report["reference"])
                self.assertEqual(report["reference_status"], "empty_intersection")
                self.assertTrue(all(not run["exactly_feasible"] for run in report["runs"]))
                self.assertEqual(report["runs"][0]["status"], "feasibility_tolerance_met")

    def test_cli_preserves_decimal_gap_below_binary64_resolution(self):
        command = [sys.executable, "projection.py", "solve", "-"]
        data = '{"target":[1,0],"constraints":[[1,0,1],[-1,0,-1.0000000000000000001]]}'
        result = subprocess.run(command, input=data, text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["reference_status"], "empty_intersection")

    def test_varied_geometry_and_independently_checkable_certificates(self):
        result = experiment(250, 1e-8)
        by_name = {case["case"]: case for case in result["cases"]}
        expected = {
            "geometry-box-corner": (1, -1),
            "geometry-triangle-edge": (1.5, 0.5),
            "geometry-line": (0, 3),
            "geometry-point": (0, 0),
            "geometry-interior": (0.5, 0.5),
            "geometry-empty-triangle": None,
        }
        self.assertEqual(result["geometric_holdouts"], len(expected))
        for name, point in expected.items():
            with self.subTest(case=name):
                self.assertEqual(by_name[name]["reference"], point)
        for case in result["cases"]:
            certificate = case["reference_certificate"]
            if certificate is None:
                continue
            with self.subTest(certificate=case["case"]):
                target = list(map(Fraction, case["exact_problem"]["target"]))
                x, y = map(Fraction, certificate["point"])
                constraints = [tuple(map(Fraction, row))
                               for row in case["exact_problem"]["constraints"]]
                self.assertTrue(all(a*x + b*y <= c for a, b, c in constraints))
                normal = [Fraction(0), Fraction(0)]
                for index, coefficient in certificate["multipliers"]:
                    a, b, c = constraints[index]
                    coefficient = Fraction(coefficient)
                    self.assertGreaterEqual(coefficient, 0)
                    self.assertEqual(coefficient * (a*x + b*y - c), 0)
                    normal[0] += a * coefficient
                    normal[1] += b * coefficient
                self.assertEqual(normal, [target[0] - x, target[1] - y])
                self.assertEqual(Fraction(certificate["objective"]),
                                 ((x - target[0])**2 + (y - target[1])**2) / 2)

    def test_feasible_and_unbounded_inputs(self):
        plane = [Halfspace(2, 0, 2)]
        self.assertEqual(exact_point((3, 5), plane), (1, 5))
        self.assertEqual(exact_point((0, 5), plane), (0, 5))
        self.assertEqual(exact_point((3, 5), []), (3, 5))
        self.assertEqual(project((3, 5), [], "dykstra")["point"], (3, 5))

    def test_conflict_and_budget(self):
        conflict = [Halfspace(1, 0, 0), Halfspace(-1, 0, -1)]
        self.assertIsNone(exact_point((0, 0), conflict))
        report = project((0, 0), conflict, "dykstra", sweeps=2)
        self.assertEqual(report["status"], "budget_exhausted")
        self.assertGreater(report["trace"][-1]["violation"], 0)
        self.assertLess(report["trace"][-1]["surrogate_objective_minus_dual"], 0)

    def test_rejects_nonfinite_and_zero_normal(self):
        for args in [(0, 0, 1), (1, 0, math.inf), (math.nan, 0, 1)]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                Halfspace(*args)

    def test_cli_reads_problem_writes_json_and_reports_bad_input(self):
        command = [sys.executable, "projection.py", "solve", "-"]
        data = {"target": [-2, -1], "constraints": [[-1, 0, 0], [-1, -1, 0]]}
        result = subprocess.run(command, input=json.dumps(data), text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["reference"], [0, 0])
        error = subprocess.run(command, input='{"target":null}', text=True, capture_output=True)
        self.assertEqual(error.returncode, 2)
        self.assertIn("error:", error.stderr.lower())


if __name__ == "__main__":
    unittest.main()

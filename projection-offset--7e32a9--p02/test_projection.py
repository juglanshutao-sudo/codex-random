import json
import math
import subprocess
import sys
import unittest

from projection import Halfspace, exact_point, project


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
        self.assertLess(corrected["trace"][-1]["certificate_gap"], 1e-8)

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

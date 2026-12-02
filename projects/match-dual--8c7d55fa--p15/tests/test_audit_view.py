import json
import unittest

from test_cli import ROOT, run
from test_core import case
from solve import solve
from verify import verify


class AuditView(unittest.TestCase):
    def test_explains_real_assignments_and_prices(self):
        review = run(ROOT / "verify.py", "--explain", ROOT / "examples/lab-shift.json",
                     ROOT / "examples/lab-shift.proof.json")
        self.assertEqual(review.returncode, 0, review.stderr)
        for detail in ["校验浊度仪 → 工位乙", "成本 -4", "原目标 -10", "对偶下界 -10", "闲置资源：备用台"]:
            self.assertIn(detail, review.stdout)

    def test_explains_exact_hall_obstruction(self):
        review = run(ROOT / "verify.py", "--explain", ROOT / "examples/outage.json",
                     ROOT / "examples/outage.proof.json")
        self.assertEqual(review.returncode, 0, review.stderr)
        for detail in ["缺额 1", "校验浊度仪", "校验酸度计", "工位甲"]:
            self.assertIn(detail, review.stdout)
        self.assertNotIn("工位丙", review.stdout)

    def test_explanation_requires_full_verification(self):
        proof = json.loads((ROOT / "examples/lab-shift.proof.json").read_text())
        proof["cost"] = -9999
        review = run(ROOT / "verify.py", "--explain", ROOT / "examples/lab-shift.json", "-",
                     data=json.dumps(proof))
        self.assertEqual(review.returncode, 2)
        self.assertEqual(review.stdout, "")

    def test_rectangular_false_optimum_even_with_equal_claimed_objectives(self):
        problem = case([[5, 0]])
        false_proof = {**solve(problem), "assignment": ["R0"], "cost": 5, "u": [0], "v": [5, 0]}
        with self.assertRaisesRegex(ValueError, "非正"):
            verify(problem, false_proof)

    def test_unused_resource_negative_creates_duality_gap(self):
        problem = case([[0, 3]])
        wrong_bound = {**solve(problem), "v": [0, -2]}
        with self.assertRaisesRegex(ValueError, "下界"):
            verify(problem, wrong_bound)

    def test_checker_accepts_an_alternate_optimum(self):
        problem = case([[1, 1], [1, 1]])
        proof = solve(problem)
        alternate = {**proof, "assignment": list(reversed(proof["assignment"]))}
        self.assertEqual(verify(problem, alternate)["primal_cost"], 2)

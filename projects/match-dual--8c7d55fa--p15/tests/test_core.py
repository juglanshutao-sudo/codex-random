"""Direct mathematical contracts; the final tests invoke isolated executables."""
import copy
import importlib.util
import unittest


def case(costs, columns=None):
    columns = len(costs[0]) if costs else (columns or 0)
    return {"tasks": [f"T{i}" for i in range(len(costs))],
            "resources": [f"R{i}" for i in range(columns)], "costs": costs}


class Core(unittest.TestCase):
    def setUp(self):
        for module in ("solve", "verify"):
            self.assertIsNotNone(importlib.util.find_spec(module), f"{module}.py is required")
        from solve import solve
        from verify import verify
        self.solve = solve
        self.verify = verify

    def test_displacement_negative_forbidden_rectangular(self):
        # Greedy would give T0 R0 and strand T1. R3 remains unused.
        problem = case([[-7, -4, None, 30], [-5, None, None, None], [None, -3, 1, 40]])
        proof = self.solve(problem)
        self.assertEqual((proof["assignment"], proof["cost"]), (["R1", "R0", "R2"], -8))
        self.verify(problem, proof)

    def test_infeasible_subset_amid_spare_resources(self):
        problem = case([[0, None, None, None], [2, None, None, None], [None, 4, 5, 6]])
        proof = self.solve(problem)
        self.assertEqual(set(proof["tasks"]), {"T0", "T1"})
        self.assertEqual(proof["neighbors"], ["R0"])
        self.verify(problem, proof)

    def test_empty_and_tall(self):
        for costs, width, verdict in [([], 2, "optimal"), ([[], []], 0, "infeasible"),
                                      ([[0], [-2]], 1, "infeasible"), ([], 0, "optimal")]:
            with self.subTest(costs=costs):
                problem = case(costs, width)
                proof = self.solve(problem)
                self.assertEqual(proof["status"], verdict)
                self.verify(problem, proof)

    def test_large_integer_precision(self):
        large = 10**160
        problem = case([[large + 1, large], [0, 0]])
        proof = self.solve(problem)
        self.assertEqual(proof["assignment"], ["R1", "R0"])
        self.assertEqual(proof["cost"], large)
        self.verify(problem, proof)

    def test_tampering_and_shape(self):
        problem = case([[1, 5, None], [2, 0, 9]])
        proof = self.solve(problem)
        for key, value in [("assignment", ["R0", "R0"]), ("assignment", ["R2", "R1"]),
                           ("assignment", ["R1", "R0"]), ("cost", True), ("cost", 2),
                           ("u", [5, 4]), ("u", [1, False]), ("v", [0, 0, 1]),
                           ("instance_sha256", ""), ("format", "v0"), ("u", []),
                           ("unknown", 0)]:
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                self.verify(problem, {**proof, key: value})
        changed = copy.deepcopy(problem)
        changed["costs"][1][2] = 10
        with self.assertRaises(ValueError):
            self.verify(changed, proof)

    def test_reject_invalid_hall_witness(self):
        problem = case([[0, None, None], [1, None, None], [None, 0, 1]])
        proof = self.solve(problem)
        for key, value in [("tasks", []), ("tasks", ["T0", "T0"]), ("tasks", ["T0"]),
                           ("tasks", ["T9"]), ("neighbors", []), ("neighbors", ["R0", "R1"])]:
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                self.verify(problem, {**proof, key: value})

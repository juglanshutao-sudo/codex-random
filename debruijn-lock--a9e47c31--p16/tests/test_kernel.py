import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]


def cli(*args, source=None):
    return subprocess.run([sys.executable, str(ROOT / "cli.py"), *args],
                          input=source, capture_output=True, text=True)


class KernelTests(unittest.TestCase):
    def test_predeclared_witnesses(self):
        for case in json.loads((ROOT / "evidence/v0.json").read_text()):
            with self.subTest(case=case["source"]):
                result = cli("--json", "--steps", str(case["steps"]), case["source"])
                self.assertEqual(result.returncode, 3 if case["status"] == "budget" else 0, result.stderr)
                output = json.loads(result.stdout)
                self.assertEqual(output["status"], case["status"])
                self.assertEqual(output["initial"]["db"], case["initial_db"])
                self.assertEqual(output["final"]["db"], case["final_db"])
                self.assertEqual([s["path"] for s in output["trace"]], case["paths"])

    def test_freshness_and_normal_order(self):
        from calculus import parse, named, run
        term = parse("λz. z x0 x1")
        self.assertEqual(named(term), "λx2. x2 x0 x1")
        self.assertEqual(parse(named(term)), term)
        result = run(parse("(λx. result) ((λz.z z) (λz.z z))"), 1)
        self.assertEqual(result["final"]["named"], "result")

    def test_shift_and_substitution(self):
        from calculus import Bound, Lam, App, Free, shift, substitute
        self.assertEqual(shift(Lam(App(Bound(1), Bound(0))), 1),
                         Lam(App(Bound(2), Bound(0))))
        self.assertEqual(substitute(Lam(App(Bound(1), Bound(0))), 0, Bound(0)),
                         Lam(App(Bound(1), Bound(0))))
        self.assertEqual(substitute(Lam(Bound(1)), 0, Free("z")), Lam(Free("z")))

    def test_diagnostic(self):
        result = cli("--json", source="λx.\n (x")
        self.assertEqual(result.returncode, 2)
        self.assertIn("line 2, column 4", result.stderr)
        self.assertIn("^", result.stderr)

    def test_exact_budget_and_zero(self):
        for term, budget, code in [("a", 0, 0), ("(λx.x) z", 0, 3), ("(λx.x) z", 1, 0)]:
            result = cli("--steps", str(budget), "--json", term)
            self.assertEqual(result.returncode, code, result.stderr)

    def test_successor(self):
        result = cli("--json", source=(ROOT / "examples/successor.lambda").read_text())
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data["final"]["db"], "(λ (λ (#1 (#1 (#1 #0)))))")
        self.assertEqual(len(data["trace"]), 3)

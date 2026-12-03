from itertools import permutations
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from atoms import report
from check import evaluate, normal
from syntax import Abs, Atom, InputError, Var, assignment, problem, show, variables
from unify import act, inverse, solve
from validate import ROOT, systems


class Rules(unittest.TestCase):
    def test_three_cycle_direction(self):
        g = problem("(a b)(b c)*X = a")[0]
        p = g.left.perm
        self.assertEqual([act(p, Atom(a)).name for a in "abc"], list("bca"))
        self.assertEqual(solve([g]).substitution["X"], Atom("c"))
        self.assertTrue(evaluate(g, {"X": Atom("c")}))

    def test_all_permutations_roundtrip(self):
        for sequence in permutations("abcd"):
            p = tuple((a, b) for a, b in zip("abcd", sequence) if a != b)
            original = Var("X", p)
            decoded = problem(show(original) + " = X")[0].left
            self.assertEqual(decoded, original)
            for letter in "abcde":
                self.assertEqual(act(inverse(p), act(p, Atom(letter))), Atom(letter))

    def test_source_freshness_wakes(self):
        r = solve(problem("a # (a b)*X\nX = (b c)*Y\nY = c"))
        self.assertEqual(r.conflict["goal"], "c # c")
        self.assertIn("L1", r.conflict["source"])

    def test_application_is_idempotent(self):
        r = solve(problem("X = f(Y)\nY = (b c)*Z\nZ = [a]a"))
        self.assertFalse(r.conflict)
        self.assertTrue(all(not variables(t) for t in r.substitution.values()))
        self.assertEqual(show(r.substitution["X"]), "f([a]a)")

    def test_indirect_occurs(self):
        self.assertEqual(report(problem("X = f(Y)\nY = (b c)*X"))["conflict"]["reason"], "occurs check")

    def test_open_semantic_checker_distinguishes_contexts(self):
        g = problem("[a]X = [b]X")[0]
        self.assertFalse(evaluate(g, {}))
        self.assertFalse(evaluate(g, {}, {("a", "X")}))
        self.assertTrue(evaluate(g, {}, {("a", "X"), ("b", "X")}))

    def test_shadowing(self):
        self.assertTrue(evaluate(problem("[a][a]a = [b][c]c")[0], {}))
        self.assertFalse(evaluate(problem("[a][a]a = [b][c]b")[0], {}))

    def test_capture_convention(self):
        self.assertEqual(report(problem("[a]X = [b]b"))["substitution"], {"X": "a"})
        self.assertEqual(report(problem("[a]X = [b]a"))["status"], "unsatisfiable")

    def test_all_cases_symbolically_checked(self):
        for name, text in systems().items():
            with self.subTest(name=name):
                self.assertIn(report(problem(text))["status"], ("unsatisfiable", "solved"))

    def test_input_invalid(self):
        for line in ["X # a", "[A]a = b", "a = p(b,)", "a = b junk", "a = !", "(a b)X = a"]:
            with self.subTest(line=line), self.assertRaisesRegex(InputError, "column"):
                problem(line)
        for text in ["X := a\nX := b", "X := p(Y)"]:
            with self.assertRaises(InputError):
                assignment(text)


class Command(unittest.TestCase):
    def cli(self, *args, input=""):
        return subprocess.run([sys.executable, "-B", str(ROOT / "atoms.py"), *args],
                              input=input, capture_output=True, text=True, cwd=ROOT)

    def test_witness_rejection_and_parse_error(self):
        for filename, expected in [("rebind.good", 0), ("rebind.bad", 1)]:
            p = self.cli("check", "examples/rebind.nom", f"examples/{filename}", "--json")
            self.assertEqual(p.returncode, expected, p.stdout + p.stderr)
        p = self.cli("check", "examples/rebind.nom", "-", input="X := a")
        self.assertEqual(p.returncode, 2)
        self.assertIn("missing ['Y']", p.stderr)

    def test_replay_solved_and_failed(self):
        with tempfile.TemporaryDirectory() as temp:
            for name, expected in [("rebind", 0), ("cycle", 1)]:
                path = f"examples/{name}.nom"
                first = self.cli("solve", path, "--json")
                self.assertEqual(first.returncode, expected)
                cert = Path(temp) / "cert.json"
                cert.write_text(first.stdout)
                self.assertEqual(self.cli("replay", path, str(cert)).returncode, 0)
                obj = json.loads(first.stdout)
                obj["trace"].pop()
                cert.write_text(json.dumps(obj))
                self.assertEqual(self.cli("replay", path, str(cert)).returncode, 1)

    def test_empty_and_comments(self):
        output = self.cli("solve", "-", "--json", input="// comment only\n")
        self.assertEqual(json.loads(output.stdout)["witness"], {})
        self.assertEqual(output.returncode, 0)


if __name__ == "__main__":
    unittest.main()

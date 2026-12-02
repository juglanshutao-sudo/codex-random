import itertools
import random
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

try:
    import lineage
except ModuleNotFoundError:
    lineage = None


class InferenceTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(lineage, "inference module is missing")

    def test_principal_types(self):
        cases = {
            "fun x -> x": "'a -> 'a",
            "fun f -> fun g -> fun x -> f (g x)": "('a -> 'b) -> ('c -> 'a) -> 'c -> 'b",
            "let i = fun x -> x in i i": "'a -> 'a",
            "let id = fun x -> x in (id 3, id false)": "(Int, Bool)",
            "fun x -> let alias = x in succ alias": "Int -> Int",
            "let f = fun z -> (z, z) in (fst (f 1), snd (f true))": "(Int, Bool)",
            "let x = 1 in (let x = true in x, x)": "(Bool, Int)",
            "fun x -> let keep = fun y -> x in (keep 1, keep true)": "'a -> ('a, 'a)",
            "fun f -> if f true then f false else true": "(Bool -> Bool) -> Bool",
            "fun p -> (fst p, snd p)": "('a, 'b) -> ('a, 'b)",
        }
        for program, expected in cases.items():
            with self.subTest(program=program):
                self.assertEqual(lineage.principal(program), expected)

    def test_rejection_spans(self):
        cases = [
            ("fun x -> x x", "infinite-type", "x", 11),
            ("fun f -> (f 1, f true)", "type-mismatch", "true", 17),
            ("fun x -> let alias = x in (succ alias, not alias)", "type-mismatch", "alias", 43),
            ("let f = f in f", "unbound-name", "f", 8),
            ("if true then 1 else false", "type-mismatch", "false", 20),
            ("let b = true in\n  b 2", "not-callable", "b", 18),
            ("1 # ok\n@", "syntax", "@", 7),
            ("fun x ->", "syntax", "", 8),
        ]
        for program, code, blamed, start in cases:
            with self.subTest(program=program):
                with self.assertRaises(lineage.Problem) as caught:
                    lineage.principal(program)
                issue = caught.exception
                self.assertEqual((issue.code, issue.start, program[issue.start:issue.end]),
                                 (code, start, blamed))

    def test_finite_model_shared_or_fresh(self):
        values = {"Int": "1", "Bool": "true", "(Int, Bool)": "(1, false)"}
        for left, right in itertools.product(values, repeat=2):
            body = f"(f {values[left]}, f {values[right]})"
            self.assertEqual(lineage.principal(f"let f = fun x -> x in {body}"),
                             f"({left}, {right})")
            if left != right:
                with self.assertRaises(lineage.Problem):
                    lineage.principal("fun f -> " + body)
            else:
                self.assertEqual(lineage.principal("fun f -> " + body),
                                 f"({left} -> 'a) -> ('a, 'a)")

    def test_generated_ground_types_and_alpha_renaming(self):
        rng = random.Random(20261201)
        def ground(depth):
            choice = rng.randrange(6) if depth else rng.randrange(2)
            if choice < 2:
                return [("0", "Int"), ("false", "Bool")][choice]
            left, lt = ground(depth - 1)
            right, rt = ground(depth - 1)
            if choice == 2:
                return f"({left}, {right})", f"({lt}, {rt})"
            if choice == 3:
                return f"(fst ({left}, {right}))", lt
            if choice == 4:
                return f"(snd ({left}, {right}))", rt
            return f"(if true then {left} else {left})", lt
        for _ in range(120):
            term, expected = ground(4)
            for binder in ("project", "renamed"):
                source = f"let {binder} = fun x -> x in {binder} {term}"
                self.assertEqual(lineage.principal(source), expected, source)

    def test_cli_errors_and_stdin(self):
        cmd = [sys.executable, str(ROOT / "lineage.py")]
        good = subprocess.run(cmd, input="let id = fun x -> x in id id", text=True, capture_output=True)
        self.assertEqual((good.returncode, good.stdout), (0, "'a -> 'a\n"))
        bad = subprocess.run(cmd, input="let x = 1 in\n  x true", text=True, capture_output=True)
        self.assertEqual(bad.returncode, 1)
        self.assertIn("<stdin>:2:3", bad.stderr)
        self.assertIn("  x true\n  ^", bad.stderr)
        self.assertEqual(bad.stdout, "")

if __name__ == "__main__":
    unittest.main()

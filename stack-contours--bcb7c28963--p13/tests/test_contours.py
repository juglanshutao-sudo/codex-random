from copy import deepcopy
from fractions import Fraction as Q
from pathlib import Path
import json
import os
import random
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from certificate import verify
from compiler import compile_source
from contours import environment
from language import Problem
from machine import execute, inspect_code


class CompilerTests(unittest.TestCase):
    def test_grammar_and_exact_values(self):
        for source, expected in [
            ("- - -2", -2), ("+(3 + 5)*-2", -16), ("1/3+1/6", Q(1, 2)),
            ("12/3/2", 2), ("12/(3/2)", 8), ("5-2-1", 2), ("4+-+-2", 6),
            ("(_1--3)/2", Q(5, 2)), ("000012 + (\n0)", 12),
        ]:
            with self.subTest(source=source):
                p = compile_source(source)
                verify(p)
                for mode in ("left", "optimal"):
                    self.assertEqual(execute(p[mode], {"_1": Q(2)}), expected)

    def test_errors(self):
        for source in ["", " \n", "2 x", "a(b)", "()", "-", "(a+", "a + / b",
                       "(a", "2)", "x=1", "1.0", "3**4", "a[0]", "1"*65,
                       "-" * 1023 + "1", " " * 8193]:
            with self.subTest(source=source[:60]), self.assertRaises(Problem):
                compile_source(source)

    def test_depth_boundaries(self):
        for source in ["-"*1022 + "2", "("*4000+"3"+")"*4000, "+".join(["1"]*512)]:
            p = compile_source(source)
            self.assertEqual(len(verify(p)), len(p["proof"]))
        self.assertEqual(len(compile_source("x"*8192)["left"]), 1)

    def test_bindings_and_faults(self):
        for pairs in [["1x=0"], ["a=1", "a=2"], ["a=1/0"], ["a=3.1"], ["x="], ["x=9"*70]]:
            with self.assertRaises(Problem):
                environment(pairs)
        for code, bindings, reason in [
            ("x*y", [], "missing variables: x, y"), ("(11/5)/(x-1)", ["x=1"], "division by zero"),
            ("2/(-3/4)", [], "requires 2"), ("*".join(["9"*64]*45), [], "bit rational limit")
        ]:
            p = compile_source(code)
            with self.assertRaisesRegex(Problem, reason):
                execute(p["optimal"], environment(bindings), 1 if reason == "requires 2" else None)

    def test_bad_code(self):
        for code in [[], ["NEG"], [[None]], [[]], [["PUSH", 1]], [["LOAD", "3"]],
                     [["PUSH","2"],["DIV"]], [["NEG"]], [["PUSH","2"],["POS",2]],
                     [["PUSH","1"],["PUSH","2"]], [["CALL"]], [["PUSH","2"],["RNEG"]]]:
            with self.subTest(code=code), self.assertRaises(Problem):
                inspect_code(code)

    def test_tampered_certificates(self):
        base = compile_source("x-(y/3)")
        for path, value in [
            (("proof", -1, "min"), 1), (("proof", -1, "rl"), True),
            (("optimal", -1), ["RSUB", "junk"]), (("optimal", -1), ["SUB"]),
            (("left", 0, 1), "z"), (("format",), "future"),
            (("proof", 0, "min"), 1.0), (("optimal",), [["PUSH","1"]]),
            (("left", -1), ["RSUB"]), (("source",), "x-(y*3)")]:
            p = deepcopy(base)
            parent = p
            for key in path[:-1]:
                parent = parent[key]
            parent[path[-1]] = value
            with self.subTest(path=path, value=value), self.assertRaises(Problem):
                verify(p)
        # A valid stack trace of identical height can still encode a different AST.
        p = compile_source("x-y")
        p["optimal"][:2] = reversed(p["optimal"][:2])
        with self.assertRaises(Problem):
            verify(p)

    def test_seeded_semantics(self):
        rng = random.Random(20261202)
        bindings = {"x": Q(-3, 5), "y": Q(11, 7)}
        def sample(depth):
            if not depth or rng.random() < .2:
                text = rng.choice(["x", "y", "1", "2", "5"])
                return text, bindings[text] if text in bindings else Q(text)
            if rng.random() < .2:
                child, value = sample(depth-1)
                return f"-({child})", -value
            a, va = sample(depth-1)
            b, vb = sample(depth-1)
            op = rng.choice("+-*/" if vb else "+-*")
            if op == "+":
                result = va + vb
            elif op == "-":
                result = va - vb
            elif op == "*":
                result = va * vb
            else:
                result = va / vb
            return f"({a}{op}{b})", result

        for _ in range(500):
            source, expected = sample(5)
            p = compile_source(source)
            verify(p)
            for mode in ("left", "optimal"):
                self.assertEqual(execute(p[mode], bindings), expected, (source, mode))

    def test_cli_roundtrip_errors_and_reopen(self):
        def cli(*args):
            return subprocess.run([sys.executable, str(ROOT / "contours.py"), *args],
                                  capture_output=True, text=True, env={**os.environ, "PYTHONDONTWRITEBYTECODE":"1"})
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp, "quote.json")
            self.assertEqual(cli("compile", "a/(b-c/d)", "-o", path).returncode, 0)
            self.assertIn("minimum=2", cli("verify", path).stdout)
            self.assertIn("value=48/7", cli("run", path, "--var","a=48","--var","b=11",
                                           "--var","c=12","--var","d=3").stdout)
            before = path.read_bytes()
            self.assertEqual(cli("compile", "x+", "-o", path).returncode, 2)
            self.assertEqual(path.read_bytes(), before)
            path.write_text('{"a":1,"a":2}')
            self.assertIn("duplicate", cli("verify",path).stderr)
            path.write_text(json.dumps([["PUSH","4"],["PUSH","1"],["SUB"]]))
            self.assertIn("peak=2", cli("check-code",path).stdout)
            self.assertIn("budget 1", cli("check-code",path,"--budget","1").stderr)


if __name__ == "__main__":
    unittest.main()

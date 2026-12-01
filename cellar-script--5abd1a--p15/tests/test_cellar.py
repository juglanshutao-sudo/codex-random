"""Run with python3 -m unittest discover -s tests -v."""
from itertools import product
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

from cellar import compile_source, execute, inverse, LanguageError, read_stack

ROOT = Path(__file__).resolve().parents[1]


def source(body):
    return compile_source("run\n" + body + "\nend")


def load(name):
    return compile_source((ROOT / "examples" / name).read_text())


def run_cli(*args):
    return subprocess.run([sys.executable, str(ROOT / "cellar.py"), *map(str, args)],
                          text=True, capture_output=True)


class CellarTests(unittest.TestCase):
    def test_fibonacci_relation_all_byte_pairs(self):
        code = load("fibonacci.cell")
        back = inverse(code)
        outputs = set()
        # From F_7=13, F_8=21, F_9=34, the eighth matrix power is known.
        for a, b in product(range(256), repeat=2):
            expected = [(13*a + 21*b) % 256, (21*a + 34*b) % 256]
            self.assertEqual(execute(code, [a,b], "run"), expected)
            self.assertEqual(execute(back, expected, "back"), [a,b])
            outputs.add(tuple(expected))
        self.assertEqual(len(outputs), 65536)

    def test_guard_domain_and_inverse_independent(self):
        code = load("borrow.cell")
        saved = load("return.cell")
        for a in range(256):
            expected = (int(f"{a:08b}"[1:] + f"{a:08b}"[0], 2) + 9) % 256
            self.assertEqual(execute(code, [a], "run"), [a, expected])
            self.assertEqual(execute(saved, [a, expected], "run"), [a])
            with self.assertRaisesRegex(LanguageError, "expected top 0"):
                execute(saved, [a, expected ^ 1], "run")

    def test_composition_inverse_and_trace(self):
        program = "def turn\nrot\nend\nrun\nrepeat 2\nrepeat 3\ncall turn\nend\nend\nundo turn\nend"
        code = compile_source(program)
        trace = []
        self.assertEqual(execute(code, [4,5,6], "run", trace.append), [6,4,5])
        self.assertEqual(len(trace), 7)
        self.assertTrue(all(row["block"] == "turn" and row["line"] == 2 for row in trace))
        self.assertEqual(trace[-1]["op"], "unrot")
        self.assertEqual(execute(inverse(code), [6,4,5], "back"), [4,5,6])
        self.assertEqual(compile_source("run\nrepeat 0\nrot\nend\nend"), [])

    def test_primitive_known_mappings(self):
        for word, left, right in [
                ("swap", [1,2], [2,1]), ("rot", [1,2,3], [2,3,1]),
                ("unrot", [1,2,3], [3,1,2]), ("rol", [193], [131]),
                ("ror", [193], [224]), ("add", [252,8], [252,4]),
                ("sub", [10,2], [10,248]), ("mix", [240,204], [240,60]),
                ("plus 250", [44], [38]), ("minus 250", [0], [6]),
                ("push 9", [1], [1,9]), ("pop 9", [1,9], [1])]:
            self.assertEqual(execute(source(word), left, "run"), right, word)

    def test_random_composites(self):
        rng = random.Random(83)
        words = ["swap", "rot", "unrot", "rol", "ror", "mix", "sub", "add", "plus 29", "minus 41"]
        for _ in range(120):
            code = source("\n".join(rng.choices(words,k=30)))
            initial = [rng.randrange(256) for _ in range(5)]
            result = execute(code, initial, "run")
            self.assertEqual(execute(inverse(code), result, "back"), initial)

    def test_errors_and_resource_edges(self):
        for bad in ("run\nswap 1\nend","run\nplus 256\nend","def x\ncall x\nend\nrun\nend",
                    "run\npush -1\nend", "run", "run\nend\nrun\nend",
                    "run\nrepeat 4096\nrot\nrot\nrot\nend\nend"):
            with self.subTest(bad=bad), self.assertRaises(LanguageError):
                compile_source(bad)
        for bad in ("null","[true]","[1.0]","[-1]","[256]",json.dumps([0]*257)):
            with self.assertRaises(LanguageError):
                read_stack(bad)
        for word, stack, error in [("add",[],"needs 2"), ("push 2",[0]*256,"capacity"),
                                   ("pop 12",[2],"expected top 12")]:
            original = stack.copy()
            with self.assertRaisesRegex(LanguageError, error):
                execute(source(word),stack,"run")
            self.assertEqual(stack, original)

    def test_nested_provenance_in_both_directions(self):
        program = ("def take\npop 3\nend\ndef mid\nundo take\nend\nrun\n"
                   "repeat 2\ncall mid\nend\nend")
        code = compile_source(program)
        rows = []
        self.assertEqual(execute(code, [], "run", rows.append), [3,3])
        self.assertEqual([i["line"] for i in rows[1]["context"]], [8,9,5])
        self.assertEqual(rows[1]["context"][0]["iteration"], 2)
        with self.assertRaises(LanguageError) as bad:
            execute(inverse(code), [9,3], "back")
        self.assertEqual(bad.exception.context["step"], 2)
        self.assertEqual(bad.exception.context["context"][0]["iteration"], 1)
        self.assertEqual(bad.exception.context["line"], 2)

    def test_two_calls_located_on_failure(self):
        program = "def check\n pop 3\nend\nrun\n call check\n push 5\n call check\nend"
        with tempfile.TemporaryDirectory() as directory:
            file = Path(directory)/"guard.cell"
            file.write_text(program)
            run = run_cli("run", file, "[3]", "--trace")
            self.assertEqual((run.returncode,run.stdout), (2,""))
            success, push, failure = map(json.loads, run.stderr.splitlines())
            self.assertEqual(success["context"][0]["line"], 5)
            self.assertEqual(failure["context"][0]["line"], 7)
            self.assertEqual(failure["line"], 2)
            self.assertEqual(failure["op"], "pop 3")

    def test_cli_export_reload_diagnostic(self):
        with tempfile.TemporaryDirectory() as directory:
            out = run_cli("invert",ROOT/"examples"/"borrow.cell")
            self.assertEqual(out.returncode, 0)
            saved = Path(directory)/"uncompute.cell"
            saved.write_text(out.stdout)
            fresh = run_cli("run", saved, "[127,7]")
            self.assertEqual((fresh.returncode,json.loads(fresh.stdout)), (0,[127]))
            failed = run_cli("run",saved,"[127,8]","--trace")
            self.assertEqual((failed.returncode,failed.stdout), (2,""))
            lines = failed.stderr.splitlines()
            self.assertEqual([json.loads(line)["step"] for line in lines[:-1]], [1,2,3])
            self.assertIn("pop 0",lines[-1])
            self.assertIn("line 5",lines[-1])


if __name__ == "__main__":
    unittest.main()

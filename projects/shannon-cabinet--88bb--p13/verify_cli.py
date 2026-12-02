"""End-to-end formulas, precedence, skipped variables, errors and DOT export."""
import itertools
import json
import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

from cabinet import build
from expressions import parse

HERE = Path(__file__).resolve().parent


def cli(*args):
    return subprocess.run([sys.executable, "-B", str(HERE / "cabinet.py"), *args],
                          capture_output=True, text=True, cwd=HERE)


class CabinetTests(unittest.TestCase):
    def report(self, *args):
        result = cli(*args, "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)["reports"][0]

    def test_formula_oracle(self):
        rng = random.Random(1313)
        names = ["a", "b", "clk", "p"]
        rows = list(itertools.product(range(2), repeat=4))
        masks = {name: sum(bit[i] << j for j, bit in enumerate(rows)) for i, name in enumerate(names)}
        domain = (1 << 16) - 1
        ops = {"&": int.__and__, "|": int.__or__, "^": int.__xor__,
               "->": lambda a, b: (a ^ domain) | b, "<->": lambda a, b: (a ^ b) ^ domain}

        def formula(depth):
            if not depth or rng.random() < 0.25:
                name = rng.choice(names + ["0", "1"])
                return name, masks.get(name, domain if name == "1" else 0)
            text, value = formula(depth - 1)
            if rng.random() < 0.2:
                return f"!({text})", domain ^ value
            other, other_value = formula(depth - 1)
            op = rng.choice(list(ops))
            return f"({text} {op} {other})", ops[op](value, other_value)

        for _ in range(600):
            left, right = formula(5), formula(5)
            programs = [parse(expr)[0] for expr, mask in (left, right)]
            order = rng.sample(names, len(names)) + ["extra"]
            manager, report = build(programs, order, 10000)
            for label, mask in (("left", left[1]), ("right", right[1]), ("difference", left[1] ^ right[1])):
                self.assertEqual(report["satisfying"][label], mask.bit_count() * 2)
                for j, values in enumerate(rows):
                    env = dict(zip(names, values))
                    self.assertEqual(manager.evaluate(report["roots"][label], env), (mask >> j) & 1)
            self.assertEqual(report["equivalent"], left[1] == right[1])
            witness = report["counterexample"]
            if witness is not None:
                bit = rows.index(tuple(witness[n] for n in names))
                self.assertNotEqual((left[1] >> bit) & 1, (right[1] >> bit) & 1)
                self.assertEqual(list(witness), order)

    def test_precedence(self):
        for formula, expanded in [
            ("a -> b -> c", "a -> (b -> c)"),
            ("a <-> b -> !c & d ^ e | f", "a <-> (b -> (((!c & d) ^ e) | f))"),
            ("~!(a | b) ^ c", "(a | b) ^ c"),
        ]:
            self.assertTrue(self.report(formula, expanded)["equivalent"])

    def test_constants_and_free_variables(self):
        r = self.report("0", "1")
        self.assertEqual((r["counterexample"], r["satisfying"]["difference"]), ({}, 1))
        self.assertIsNone(self.report("1", "1")["counterexample"])
        order = ",".join(f"x{i}" for i in range(128))
        r = self.report("x16 & x111", "0", "--order", order)
        self.assertEqual(r["satisfying"]["left"], 2**126)
        self.assertEqual(sum(r["counterexample"].values()), 2)

    def test_rejections(self):
        for args in [("a && b", "1"), ("a b", "1"), ("(a|b", "1"), ("a)","0"),
                     ("!", "0"), ("a", "b", "--order", "a"), ("0", "1", "--order", "a,a"),
                     ("a & b", "0", "--node-limit", "1"),
                     ("a", "a", "--order", "a,b", "--alt-order", "a")]:
            result = cli(*args)
            self.assertEqual(result.returncode, 2)
            self.assertTrue(result.stderr.startswith("cabinet: "), result.stderr)
            self.assertFalse(result.stdout)

    def test_dot_preserves_input_and_existing_outputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            case = Path(tmp) / "input.json"
            original = (HERE / "examples/carry.json").read_bytes()
            case.write_bytes(original)
            hard = Path(tmp) / "hard.dot"
            link = Path(tmp) / "link.dot"
            os.link(case, hard)
            link.symlink_to(case)
            for destination in (case, hard, link):
                result = cli("--case", str(case), "--dot", str(destination))
                self.assertEqual(result.returncode, 2)
                self.assertIn("same file", result.stderr)
                self.assertEqual(case.read_bytes(), original)
            blocked = Path(tmp) / "folder"
            blocked.mkdir()
            result = cli("--case", str(case), "--dot", str(blocked))
            self.assertEqual(result.returncode, 2)
            self.assertTrue(blocked.is_dir())
            self.assertEqual(len(list(Path(tmp).iterdir())), 4)

    def test_file_and_dot(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = str(Path(tmp) / "pair.dot")
            r = self.report("--case", "examples/carry.json", "--dot", dest)
            self.assertEqual((r["satisfying"]["difference"], r["at_counterexample"]),
                             (2, {"left": 1, "right": 0}))
            graph = Path(dest).read_text()
            self.assertIn(f'difference -> n{r["roots"]["difference"]};', graph)
            self.assertEqual(graph.count('style=dashed'), r["shared_decision_nodes"])


if __name__ == "__main__":
    unittest.main(verbosity=2)

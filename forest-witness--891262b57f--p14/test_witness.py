import itertools
import json
import math
import random
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from witness import InputError, parse

BASE = Path(__file__).resolve().parent


def load(name):
    return json.loads((BASE / "examples" / (name + ".json")).read_text())


def n(name):
    return {"ref": name}


def exhaustive(document, tokens):
    """Independently enumerate leftmost expansions. Each occurrence is a path."""
    frontier = [[n(document["start"])]]
    count = 0
    while frontier:
        form = frontier.pop()
        if len(form) > len(tokens):
            continue  # No epsilon, so a sentential form never shrinks.
        first = next((i for i, x in enumerate(form) if isinstance(x, dict)), len(form))
        if form[:first] != tokens[:first]:
            continue
        if first == len(form):
            count += form == tokens
        else:
            for lhs, rhs in document["rules"]:
                if lhs == form[first]["ref"]:
                    frontier.append(form[:first] + rhs + form[first + 1:])
    return count


def check_tree(test, document, tokens, rows):
    seen = set()

    def visit(i, symbol, start, end):
        test.assertNotIn(i, seen)
        seen.add(i)
        row = rows[i]
        test.assertEqual(row["span"], [start, end])
        if isinstance(symbol, str):
            test.assertEqual(end, start + 1)
            test.assertEqual(row["token"], symbol)
            test.assertEqual(tokens[start], symbol)
            return
        lhs, rhs = document["rules"][row["rule"]]
        test.assertEqual(row["symbol"], lhs)
        test.assertEqual(lhs, symbol["ref"])
        test.assertEqual(len(rhs), len(row["children"]))
        at = start
        for wanted, child in zip(rhs, row["children"]):
            child_end = rows[child]["span"][1]
            visit(child, wanted, at, child_end)
            at = child_end
        test.assertEqual(at, end)

    visit(0, n(document["start"]), 0, len(tokens))
    test.assertEqual(len(seen), len(rows))


class ChartTest(unittest.TestCase):
    def compare(self, document, tokens):
        expected = exhaustive(document, tokens)
        result = parse(document, tokens, True)
        self.assertEqual(result["accepted"], expected > 0)
        self.assertEqual(result["ambiguous"], expected > 1)
        self.assertEqual(result["parse_count"], expected)
        trees = result["witnesses"]
        self.assertEqual(len(trees), min(expected, 2))
        for tree in trees:
            check_tree(self, document, tokens, tree)
        if len(trees) == 2:
            self.assertNotEqual(trees[0], trees[1])
        forest = result["forest"]
        actual = []
        for row in forest["nodes"]:
            actual.append(sum(math.prod(actual[i] for i in alt) for alt in row["families"]))
        self.assertEqual(expected, actual[forest["root"]] if actual else 0)

    def test_expression(self):
        expression = ["id", "+", "id", "*", "id"]
        for name, count in [("expression", 2), ("precedence", 1)]:
            doc = load(name)
            self.assertEqual(parse(doc, expression)["parse_count"], count)
            self.compare(doc, expression)

    def test_hidden_child_and_cartesian_product(self):
        doc = {"start": "S", "rules": [["S", ["(", n("A"), n("A"), ")"]],
               ["A", [n("B")]], ["A", [n("C")]], ["B", ["x"]], ["C", ["x"]]]}
        self.compare(doc, ["(", "x", "x", ")"])
        self.assertEqual(parse(doc, ["(", "x", "x", ")"])["parse_count"], 4)

    def test_seeded_differential(self):
        rng = random.Random(413)
        alphabet = ["a", "b"]
        for g in range(24):
            rules = []
            for lhs in ("S", "T"):
                choices = [["a"], ["b"], [n("S"), "a"], ["b", n("T")],
                           [n("S"), n("T")], ["a", n("S"), "a"]]
                if lhs == "S":
                    choices.append([n("T")])
                rules.extend([lhs, rhs] for rhs in rng.sample(choices, 3))
            doc = {"start": "S", "rules": rules}
            for length in range(5):
                for tokens in itertools.product(alphabet, repeat=length):
                    with self.subTest(g=g, tokens=tokens):
                        self.compare(doc, list(tokens))

    def test_catalan_and_sharing(self):
        for length in [1, 2, 3, 4, 8, 24]:
            result = parse(load("splits"), ["x"] * length)
            self.assertEqual(result["parse_count"], math.comb(2*length-2, length-1) // length)
        self.assertLess(result["packed_families"], 4000)
        for tree in result["witnesses"]:
            check_tree(self, load("splits"), ["x"] * 24, tree)

    def test_dead_recursion_and_error_frontier(self):
        self.compare({"start":"S", "rules":[["S",[n("S"),"x"]]]}, ["x"])
        self.assertEqual(parse(load("splits"), ["x", "y"])["failure"],
                         {"position":1, "expected_tokens":["x"], "could_end_here":True})
        self.assertEqual(parse(load("expression"), ["id", "+"])["failure"]["expected_tokens"], ["id"])

    def test_validation(self):
        invalid = [[], [["S", []]], [["S", [n("S")]]], [["S", [n("A")]]],
                   [["S", [n("A")]], ["A", [n("S")]], ["S", ["x"]]],
                   [["S", ["x"]], ["S", ["x"]]], [["S", [{}]]], [["S", [""]]],
                   [["S", ["x"] * 65]], [["wrong", ["x"]]]]
        for rules in invalid:
            with self.subTest(rules=rules), self.assertRaises(InputError):
                parse({"start":"S", "rules": rules}, [])
        for tokens in [None, "x", [""], ["x"] * 129]:
            with self.assertRaises(InputError):
                parse(load("splits"), tokens)

    def test_cli_files_exit_codes_and_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "grammar.json"
            file.write_text('{"start":"S","rules":[["S",["--end"]]]}')
            cmd = [sys.executable, "-B", str(BASE / "witness.py"), str(file)]
            def run(*args):
                return subprocess.run(cmd + list(args), capture_output=True, text=True)
            before = file.read_bytes()
            first = run("--forest", "--", "--end")
            self.assertEqual(first.returncode, 0)
            self.assertTrue(json.loads(first.stdout)["accepted"])
            self.assertEqual(run("--forest", "--", "--end").stdout, first.stdout)
            self.assertEqual(run("--json", "no").returncode, 1)
            self.assertEqual(file.read_bytes(), before)
            file.write_text("{")
            invalid = run()
            self.assertEqual(invalid.returncode, 2)
            self.assertIn("input error", invalid.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)

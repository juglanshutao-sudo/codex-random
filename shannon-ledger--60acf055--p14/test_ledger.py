"""Tests build expected truth values independently of the ledger's parser and graph."""
import itertools
import json
import random
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def run(case, *options):
    return subprocess.run([sys.executable, "-B", str(ROOT / "ledger.py"), "-", "--format", "json", *options],
                          input=json.dumps(case), text=True, capture_output=True)


class LedgerTests(unittest.TestCase):
    def report(self, case):
        result = run(case)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)["runs"]

    def assert_graph(self, result, left, right):
        order = result["order"]
        nodes = {n["id"]: n for n in result["nodes"]}
        roots = result["roots"]
        signatures = set()
        for n in nodes.values():
            self.assertEqual(order[n["level"]], n["variable"])
            self.assertNotEqual(n["low"], n["high"])
            signature = n["level"], n["low"], n["high"]
            self.assertNotIn(signature, signatures)
            signatures.add(signature)
            for child in (n["low"], n["high"]):
                self.assertTrue(child in (0, 1) or nodes[child]["level"] > n["level"])

        def follow(node, row):
            while node > 1:
                n = nodes[node]
                node = n["high" if row[n["variable"]] else "low"]
            return bool(node)

        expected = [0, 0, 0]
        different = []
        for bits in itertools.product((False, True), repeat=len(order)):
            row = dict(zip(order, bits))
            values = left(row), right(row), left(row) != right(row)
            for i, side in enumerate(("left", "right", "difference")):
                self.assertEqual(follow(roots[side]["id"], row), values[i])
                expected[i] += values[i]
            if values[2]:
                different.append(row)
        for i, side in enumerate(("left", "right", "difference")):
            self.assertEqual(roots[side]["models"], str(expected[i]))
        self.assertEqual(result["equivalent"], not different)
        self.assertEqual(roots["left"]["id"] == roots["right"]["id"], not different)
        witness = result["counterexample"]
        if different:
            self.assertEqual(witness["assignment"], different[0])
            self.assertEqual((witness["left"], witness["right"]), (left(different[0]), right(different[0])))
        else:
            self.assertIsNone(witness)

    def test_precedence_associativity_gaps_and_full_witness(self):
        case = dict(variables=list("zabcd"), left="a -> b -> c", right="!a & b | c ^ a",
                    orders=[list("zabcd"), list("dcabz")])
        for result in self.report(case):
            self.assert_graph(result, lambda r: not r["a"] or not r["b"] or r["c"],
                              lambda r: ((not r["a"]) and r["b"]) or (r["c"] != r["a"]))

    def test_constants_exact_large_and_empty(self):
        for names in ([], ["v" + str(i) for i in range(160)]):
            r, = self.report(dict(variables=names, left="1", right="!1"))
            self.assertEqual(r["roots"]["left"]["models"], str(2 ** len(names)))
            self.assertEqual(r["roots"]["right"]["models"], "0")
            self.assertEqual(r["counterexample"]["assignment"], dict.fromkeys(names, False))

    def test_generated_formulas_and_permutations(self):
        rng = random.Random(1401)
        ops = {"&": lambda a, b: a and b, "|": lambda a, b: a or b, "^": lambda a, b: a != b,
               "->": lambda a, b: not a or b, "<->": lambda a, b: a == b}
        def draw(depth):
            if not depth or rng.random() < .25:
                key = rng.choice("abc01")
                return (key, lambda r: key == "1" if key in "01" else r[key])
            a, f = draw(depth - 1)
            if rng.random() < .18:
                return "!(" + a + ")", lambda r: not f(r)
            b, g = draw(depth - 1)
            op = rng.choice(tuple(ops))
            return f"({a} {op} {b})", lambda r: ops[op](f(r), g(r))
        for _ in range(24):
            a, f = draw(4)
            b, g = draw(4)
            for r in self.report(dict(variables=list("abc"), left=a, right=b,
                                      orders=list(itertools.permutations("abc")))):
                self.assert_graph(r, f, g)

    def test_budget_is_unknown_with_independent_order_runs(self):
        names = list("aAbBcC")
        case = dict(variables=names, left="(a <-> A) & (b <-> B) & (c <-> C)", right="1",
                    orders=[names, list("abcABC")])
        full = self.report(case)
        budget = full[0]["allocated"]
        self.assertLess(budget, full[1]["allocated"])
        res = run(case, "--max-nodes", str(budget))
        self.assertEqual(res.returncode, 3)
        ok, unknown = json.loads(res.stdout)["runs"]
        self.assertEqual(ok["status"], "ok")
        self.assertEqual(unknown["status"], "resource_limit")
        self.assertNotIn("equivalent", unknown)

    def test_de_morgan_is_canonical(self):
        r, = self.report(dict(variables=["outside", "u", "v", "idle"], left="!(u | v)", right="!v & !u"))
        self.assert_graph(r, lambda a: not (a['u'] or a['v']), lambda a: not a['u'] and not a['v'])

    def test_malformed_input(self):
        case = dict(variables=["a"], left="a", right="0")
        for field, value in [("left", "a=0"), ("right", "a |"), ("left", "b"), ("left", "(a"),
                             ("orders", [[]]), ("variables", ["a", "a"]), ("left", "!"), ("left", "a (a)"),
                             ("orders", [["a"], ["b"]]), ("left", "a !a"), ("extra", True)]:
            with self.subTest(field=field, value=value):
                res = run({**case, field: value})
                self.assertEqual(res.returncode, 2)
                self.assertFalse(res.stdout)
                self.assertNotIn("Traceback", res.stderr)

if __name__ == "__main__":
    unittest.main(verbosity=2)

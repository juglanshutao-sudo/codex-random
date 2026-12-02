import json
from pathlib import Path
import subprocess
import sys
import unittest

from compare import compare
from ledger import LedgerError, evaluate, explain, plan, workbook


HERE = Path(__file__).resolve().parent
EXAMPLE = HERE / "examples/transit.json"


def cli(*args, stdin=None):
    return subprocess.run([sys.executable, "-B", str(HERE / "bagledger.py"), *args],
                          input=stdin, capture_output=True, text=True)


def book(op, schema=None, rows=()):
    return {"tables": {"t": {"schema": [["x", "int"]] if schema is None else schema,
                              "rows": list(rows)}}, "queries": {"demo": op}}


def run(doc):
    cat, qs = workbook(doc)
    root = plan(qs["demo"], cat)
    evaluate(root)
    return root


SCAN = {"op": "scan", "table": "t"}


class LedgerTests(unittest.TestCase):
    def test_demo_saved_and_reopened(self):
        result = cli(str(EXAMPLE), "-q", "zone_load", "--json", "--groups", "--why", '["North"]')
        self.assertEqual(result.returncode, 0, result.stderr)
        doc = json.loads(result.stdout)
        self.assertEqual(doc["groups"], [{"row": ["East"], "count": 3}, {"row": ["North"], "count": 9}])
        join = doc["why"]["inputs"][0]
        self.assertEqual([child["count"] for child in join["inputs"]], [2, 3])
        self.assertEqual(join["count"], 6)
        def walk(branch):
            self.assertEqual(sum(g["count"] for g in branch["groups"]), branch["total"])
            self.assertEqual(len(branch["groups"]), branch["distinct"])
            for child in branch["children"]:
                walk(child)
        walk(doc["plan"])

    def test_empty_input_has_typed_paths(self):
        pred = {"left": {"col": "x"}, "cmp": "=", "right": {"lit": True}}
        expr = {"op": "distinct", "input": {"op": "filter", "input": SCAN, "where": pred}}
        result = cli("-", "--check", stdin=json.dumps(book(expr)))
        self.assertEqual(result.returncode, 2)
        self.assertIn("demo.input.where: comparison requires equal types, got int and bool", result.stderr)
        pred["left"] = {"col": "xx"}
        with self.assertRaisesRegex(LedgerError, "available: x"):
            run(book(expr))

    def test_set_policy_and_why_zero(self):
        for q, expected in [("unpaired_a", 0), ("shared", 1), ("combined", 3)]:
            result = cli(str(EXAMPLE), "-q", q, "--json", "--why", '["Mill",8]')
            why = json.loads(result.stdout)["why"]
            self.assertEqual(why["count"], expected)
            self.assertEqual([v["count"] for v in why["inputs"]], [1, 2])

    def test_zero_arity(self):
        expr = {"op": "project", "columns": [], "input": SCAN}
        self.assertEqual(run(book(expr, rows=[[1], [2], [1]])).rows, {(): 3})
        self.assertEqual(run(book(expr)).rows, {})
        self.assertEqual(run(book(SCAN, schema=[], rows=[[], []])).rows, {(): 2})

    def test_large_compressed_self_join(self):
        expr = {"op": "join", "on": [["l.x", "r.x"]],
                "left": dict(SCAN, **{"as": "l"}), "right": dict(SCAN, **{"as": "r"})}
        doc = book(expr)
        doc["tables"]["t"].pop("rows")
        doc["tables"]["t"]["groups"] = [{"row": [0], "count": 10**20}]
        self.assertEqual(run(doc).rows, {(0, 0): 10**40})
        for n in [True, 0, -1]:
            doc["tables"]["t"]["groups"][0]["count"] = n
            with self.assertRaisesRegex(LedgerError, "positive integer"):
                run(doc)

    def test_reject_coercion_and_null(self):
        for item in [None, True, "1", 1.0]:
            with self.subTest(item=item), self.assertRaisesRegex(LedgerError, "expects int"):
                run(book(SCAN, rows=[[item]]))

    def test_duplicate_names_and_json_keys(self):
        result = cli("-", stdin='{"tables": {}, "tables": {}, "queries": {}}')
        self.assertEqual(result.returncode, 2)
        self.assertIn("repeats key", result.stderr)
        with self.assertRaisesRegex(LedgerError, "overlap"):
            run(book({"op": "join", "left": SCAN, "right": SCAN, "on": [["x", "x"]]}))
        with self.assertRaisesRegex(LedgerError, "schemas must match"):
            run(book({"op": "union_all", "left": SCAN, "right": {
                "op": "project", "input": SCAN, "columns": [["x", "y"]]}}))

    def test_budget_always_preserves_result_count(self):
        root = run(book({"op": "project", "input": SCAN, "columns": []}, rows=[[1], [2], [3]]))
        why = explain(root, (), 2)
        self.assertEqual(why["count"], 3)
        self.assertTrue(why["truncated"])
        self.assertEqual(len(why["inputs"]), 1)

    def test_randomized_differential(self):
        for seed in range(40):
            with self.subTest(seed=seed):
                compare(seed)


if __name__ == "__main__":
    unittest.main()

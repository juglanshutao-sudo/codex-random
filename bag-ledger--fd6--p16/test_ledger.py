import json
import random
import sqlite3
from pathlib import Path
import subprocess
import sys
import unittest

from compare import compare
from ledger import LedgerError, bag_difference, evaluate, explain, plan, workbook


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

    def test_exact_large_output_tokens_and_transcript(self):
        amount = 10**2400
        doc = book({"op": "join", "on": [["l.x", "r.x"]],
                    "left": dict(SCAN, **{"as": "l"}), "right": dict(SCAN, **{"as": "r"})})
        doc["tables"]["t"] = {"schema": [["x", "text"]],
                              "groups": [{"row": ["雪"], "count": amount}]}
        expected = "1" + "0" * 4800
        args = ["-", "--groups", "--why", '["雪","雪"]']
        raw = json.dumps(doc)
        result = cli(*args, "--json", stdin=raw)
        self.assertEqual(result.returncode, 0, result.stderr)
        # Distinguish a JSON number token from a quoted numeric string.
        parsed = json.loads(result.stdout, parse_int=lambda digits: ("number", digits))
        self.assertEqual(parsed["groups"][0]["count"], ("number", expected))
        self.assertEqual(parsed["plan"]["total"], ("number", expected))
        self.assertEqual(parsed["why"]["count"], ("number", expected))
        self.assertEqual(parsed["plan"]["groups"][0]["row"], ["雪", "雪"])
        text = cli(*args, stdin=raw)
        self.assertEqual(text.returncode, 0, text.stderr)
        self.assertEqual(text.stdout.count(expected), 4)

    @unittest.skipUnless(hasattr(sys, "get_int_max_str_digits"), "interpreter has no digit-limit setting")
    def test_conversion_keeps_a_custom_input_ceiling(self):
        # Both sides fit a caller-specified 640-digit ceiling, while the product does not.
        amount = 10**400
        expr = {"op": "join", "on": [["a.x", "b.x"]],
                "left": dict(SCAN, **{"as": "a"}), "right": dict(SCAN, **{"as": "b"})}
        doc = book(expr)
        doc["tables"]["t"] = {"schema": [["x", "int"]], "groups": [{"row": [0], "count": amount}]}
        raw = json.dumps(doc)
        cmd = [sys.executable, "-B", "-X", "int_max_str_digits=640", str(HERE / "bagledger.py"), "-", "--json"]
        ok = subprocess.run(cmd, text=True, input=raw, capture_output=True)
        self.assertEqual(ok.returncode, 0, ok.stderr)
        self.assertEqual(json.loads(ok.stdout, parse_int=str)["plan"]["total"], "1" + "0" * 800)
        over = raw.replace(str(amount), "1" + "0" * 640)
        bad = subprocess.run(cmd, text=True, input=over, capture_output=True)
        self.assertEqual(bad.returncode, 2)
        self.assertIn("640", bad.stderr)
        self.assertEqual(bad.stdout, "")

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

    def test_compare_same_totals_different_bags(self):
        doc = book(SCAN, rows=[[2], [2], [1], [4]])
        doc["tables"]["u"] = {"schema": [["x", "int"]], "rows": [[2], [3], [1], [1]]}
        doc["queries"]["reference"] = {"op": "scan", "table": "u"}
        args = ["-", "-q", "demo", "--against", "reference", "--difference-limit", "2", "--json"]
        result = cli(*args, stdin=json.dumps(doc))
        self.assertEqual(result.returncode, 1, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual((data["extra_copies"], data["missing_copies"], data["different_groups"]), (2, 2, 4))
        self.assertEqual(data["differences"], [{"row": [1], "actual": 1, "expected": 2, "delta": -1},
                                              {"row": [2], "actual": 2, "expected": 1, "delta": 1}])
        self.assertEqual(data["omitted_groups"], 2)
        self.assertEqual(data["why"]["row"], [1])
        focused = cli(*args, "--why", "[3]", "--groups", stdin=json.dumps(doc))
        parsed = json.loads(focused.stdout)
        self.assertEqual([parsed["why"][side]["count"] for side in ("actual", "expected")], [0, 1])
        self.assertEqual(parsed["plans"]["expected"]["total"], 4)

    def test_compare_empty_and_schema_mismatch(self):
        doc = book(SCAN)
        doc["queries"]["other"] = {"op": "distinct", "input": SCAN}
        args = ["-", "-q", "demo", "--against", "other", "--json"]
        result = cli(*args, stdin=json.dumps(doc))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(json.loads(result.stdout)["equal"])
        self.assertNotIn("why", json.loads(result.stdout))
        doc["queries"]["other"] = {"op": "project", "columns": [], "input": SCAN}
        error = cli(*args, stdin=json.dumps(doc))
        self.assertEqual(error.returncode, 2, error.stderr)
        self.assertIn("ordered schemas must match", error.stderr)
        self.assertEqual(error.stdout, "")

    def test_comparison_summary_against_sql(self):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.execute("CREATE TABLE samples(value INTEGER, lhs INTEGER, rhs INTEGER)")
        for seed in range(64):
            rng = random.Random(seed)
            a = [[rng.randrange(8)] for _ in range(rng.randrange(20))]
            b = [[rng.randrange(8)] for _ in range(rng.randrange(20))]
            db.execute("DELETE FROM samples")
            db.executemany("INSERT INTO samples VALUES (?,1,0)", a)
            db.executemany("INSERT INTO samples VALUES (?,0,1)", b)
            differences = list(db.execute("SELECT value, SUM(lhs), SUM(rhs) FROM samples GROUP BY value "
                                          "HAVING SUM(lhs) <> SUM(rhs) ORDER BY value"))
            limit = rng.randrange(1, 6)
            result = bag_difference(run(book(SCAN, rows=a)), run(book(SCAN, rows=b)), limit)
            with self.subTest(seed=seed):
                self.assertEqual(result["different_groups"], len(differences))
                self.assertEqual(result["equal"], not differences)
                self.assertEqual(result["differences"], [
                    dict(row=(v,), actual=x, expected=y, delta=x-y) for v, x, y in differences[:limit]])
                self.assertEqual(result["extra_copies"], sum(max(0, x - y) for v, x, y in differences))
                self.assertEqual(result["missing_copies"], sum(max(0, y - x) for v, x, y in differences))
                self.assertEqual(result["omitted_groups"], max(0, len(differences) - limit))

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

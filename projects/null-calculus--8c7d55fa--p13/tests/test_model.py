import contextlib
import io
import itertools
import json
from pathlib import Path
import sqlite3
import unittest

from checker import check
from evaluator import evaluate
from grammar import InputError, Parser
from logic import truth
from nullcheck import load_case, main

# These normal SELECT expressions are fixed authored fixtures. SQLite parses
# their original precedence independently of our parser or canonical SQL renderer.
FIXTURES = (
    "x = y", "x <> y", "x != y", "x < y", "x > y", "x <= y", "x >= y",
    "x IS NULL", "x IS NOT NULL", "x IS DISTINCT FROM y", "x IS NOT DISTINCT FROM y",
    "NOT x = y AND x < 1 OR y >= 0", "NOT (x = y AND x < 1 OR y >= 0)",
    "NOT NOT x <> 0", "x = 1 OR y < 1 AND x >= y",
    "x IN (0, y, NULL, -1)", "x NOT IN (y, NULL)", "x NOT IN (1)",
    "x BETWEEN y AND 1 OR y IS NULL", "x NOT BETWEEN 1 AND -1",
    "NOT x BETWEEN 0 AND 1 AND y IS NULL", "TRUE OR FALSE AND x = NULL",
    "(x = y) IS TRUE", "(x = y) IS NOT FALSE", "(x <> y) IS NULL",
    "NOT NULL", "NULL OR x = 0", "TRUE AND NULL", "NULL",
    "NULL IS DISTINCT FROM NULL", "NULL IS NOT NULL", "NULL = NULL",
    "s IN ('O''Brien', '北京')", "s <> 'é'", "s < '二'", "s BETWEEN 'A' AND '𐀀'",
    "s IS NOT DISTINCT FROM 'a'", "x >= -9223372036854775808 AND x < 9223372036854775807",
)


class ModelTests(unittest.TestCase):
    def test_independent_source_forms(self):
        with sqlite3.connect(":memory:") as db:
            for expr in FIXTURES:
                kinds = {"x": "integer", "y": "integer", "s": "text"}
                tree = Parser(expr, kinds).parse()
                query = (f"WITH t(x,y,s) AS (VALUES(?,?,?)) "
                         f"SELECT {expr}, EXISTS(SELECT 1 FROM t WHERE {expr}) FROM t")
                for x, y, s in itertools.product([None, -1, 0, 1], [None, -1, 0, 1],
                                                  [None, "", "O'Brien", "é", "北京", "𐀀"]):
                    with self.subTest(expr=expr, x=x, y=y, s=s):
                        val, kept = db.execute(query, (x, y, s)).fetchone()
                        evaluated = evaluate(tree, {"x": x, "y": y, "s": s})
                        self.assertEqual(evaluated, truth(val))
                        self.assertEqual(evaluated.value == "TRUE", bool(kept))

    def test_documented_examples(self):
        expected = {"shipping": (1, 0), "range": (0, 0), "billing": (5, 4),
                    "blocklist": (2, 2), "payroll-scope": (0, 0), "empty-scope": (0, 0)}
        for name, counts in expected.items():
            with self.subTest(name=name):
                r = check(load_case(f"examples/{name}.json"), verify=True)
                self.assertEqual((r["expression"]["difference_rows"], r["where"]["difference_rows"]), counts)
                self.assertEqual(sum(sum(c.values()) for c in r["joint_counts"].values()), r["examined_rows"])

    def test_scalars_and_constants(self):
        r = check({"domains": {}, "left": "NULL IS NULL", "right": "FALSE"}, verify=True)
        self.assertEqual(r["domain_rows"], 1)
        self.assertEqual(r["where"]["witness"]["row"], {})
        c = {"domains": {"X": [None]}, "left": "x = 'Q'", "right": "x IS NOT NULL"}
        self.assertEqual(check(c, verify=True)["expression"]["difference_rows"], 1)

    def test_canonical_minimum_stable(self):
        case = {"domains": {"Y": [2, None, -1], "X": [2, -1, None]},
                "left": "y <> x", "right": "FALSE"}
        r = check(case, verify=True)
        self.assertEqual(r["where"]["witness"]["row"], {"x": -1, "y": 2})
        self.assertEqual(r["where"]["witness"]["index"], 6)
        case["domains"] = {"x": [None, 2, -1], "y": [None, 2, -1]}
        self.assertEqual(check(case)["where"], r["where"])

    def test_reject_invalid_domains_or_syntax(self):
        base = {"domains": {"x": [0]}, "left": "x = 0", "right": "TRUE"}
        for change in [{"domains": {"X": [0], "x": [0]}}, {"domains": {"x": []}},
                       {"domains": {"x": [0, 0]}}, {"domains": {"x": [True]}},
                       {"domains": {"x": [0, "1"]}}, {"domains": {"x": [2**63]}},
                       {"domains": {"x": [3.2]}}, {"left": "x IN ()"},
                       {"left": "x BETWEEN 1"}, {"left": "xx = 2"}, {"left": "x < '1'"},
                       {"left": "x = 9223372036854775808"}, {"left": "(x = 1"},
                       {"left": "TRUE FALSE"}, {"left": "NOT " * 181 + "TRUE"},
                       {"left": "x=1AND x=0"}, {"typo": "TRUE"}]:
            with self.subTest(change=change), self.assertRaises(InputError):
                check({**base, **change})
        with self.assertRaisesRegex(InputError, "超过"):
            check({**base, "domains": {"x": [0, 1]}}, max_rows=1)

    def test_cli_contract(self):
        for example, mode, status in [("shipping", "where", 0), ("shipping", "expression", 1),
                                      ("range", "both", 0), ("empty-scope", "where", 1)]:
            with contextlib.redirect_stdout(io.StringIO()) as output:
                self.assertEqual(main([f"examples/{example}.json", "--json", "--sqlite",
                                       "--require", mode]), status)
                self.assertIn("joint_counts", json.loads(output.getvalue()))
        with contextlib.redirect_stderr(io.StringIO()) as err:
            self.assertEqual(main(["examples/range.json", "--max-rows", "1"]), 2)
            self.assertIn("6 行", err.getvalue())

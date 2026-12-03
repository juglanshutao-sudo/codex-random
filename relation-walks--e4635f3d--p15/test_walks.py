"""Offline, repeatable acceptance and differential tests. Run: python3 -B test_walks.py"""
import copy
import io
import json
import random
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from catalogue import Graph, compare, issue, replay
from engine import query
from oracle import accepts, distances, reachable
from pathlang import parse
from walks import main

HERE = Path(__file__).resolve().parent


def tiny(edges):
    nodes = [{"id": key} for key in "ABCD"]
    return Graph({"nodes": nodes, "edges": [
        {"id": key, "from": src, "label": label, "to": dst} for key, src, label, dst in edges]})


class Tests(unittest.TestCase):
    def test_product_state_revisit_and_parallel(self):
        edges = [("second", "A", "r", "B"), ("first", "A", "r", "B"),
                 ("loop", "B", "r", "B"), ("finish", "B", "s", "C")]
        for order in (edges, edges[::-1]):
            graph = tiny(order)
            self.assertEqual(query(graph, "A", parse("r/r/s")),
                             {"C": [("first", "+"), ("loop", "+"), ("finish", "+")]})
            self.assertEqual(query(graph, "C", parse("^(r/s)")),
                             {"A": [("finish", "-"), ("first", "-")],
                              "B": [("finish", "-"), ("loop", "-")]})
            self.assertEqual(query(graph, "A", parse("r/^r")),
                             {"A": [("first", "+"), ("first", "-")],
                              "B": [("first", "+"), ("loop", "-")]})

    def test_shortest_counts_real_edges_only(self):
        graph = tiny([("ab", "A", "s", "B"), ("bc", "B", "s", "C"), ("ac", "A", "t", "C")])
        expr = "s/s|(x?/(y?|z?)/(a?|(b?/c?))/t)"
        self.assertEqual(query(graph, "A", parse(expr)), {"C": [("ac", "+")]})
        self.assertTrue(replay(graph, issue(graph, "A", expr), audit=True))

    def test_epsilon_and_no_hits(self):
        graph = tiny([("loop", "A", "r", "A")])
        self.assertEqual(query(graph, "A", parse("(r?)*")), {"A": []})
        self.assertEqual(query(graph, "A", parse("r+")), {"A": [("loop", "+")]})
        self.assertEqual(query(graph, "D", parse("r+")), {})
        self.assertEqual(query(graph, "D", parse("r*")), {"D": []})
        self.assertTrue(accepts(parse("^((r?)*)"), []))

    def test_word_orientation(self):
        tree = parse("^(a/^b)")
        self.assertTrue(accepts(tree, [("b", "+"), ("a", "-")]))
        for bad in [[("a", "-"), ("b", "+")], [("b", "-"), ("a", "-")], []]:
            self.assertFalse(accepts(tree, bad))
        graph = tiny([("loop", "A", "x", "A")])
        wrong = issue(graph, "A", "^x")
        wrong["hits"][0]["steps"][0]["direction"] = "+"
        with self.assertRaisesRegex(ValueError, "signed labels"):
            replay(graph, wrong)

    def test_bad_inputs(self):
        for expr in ("", "a||b", "(/r)", "x/", "r**", "a b", "(r", "a]", '"unfinished', '""'):
            with self.subTest(expr=expr), self.assertRaisesRegex(ValueError, "character"):
                parse(expr)
        graph = tiny([("q", "A", "旧/版", "B")])
        self.assertEqual(query(graph, "A", parse('"旧/版"')), {"B": [("q", "+")]})
        with self.assertRaisesRegex(ValueError, "unknown start"):
            query(graph, "Z", parse("r"))
        with self.assertRaisesRegex(ValueError, "duplicate edge"):
            tiny([("q", "A", "r", "B"), ("q", "A", "s", "B")])
        with self.assertRaisesRegex(ValueError, "unknown endpoint"):
            tiny([("q", "A", "r", "Z")])

    def test_audit_detects_omission_and_nonminimal(self):
        graph = tiny([("loop", "A", "r", "A")])
        result = issue(graph, "A", "r*")
        too_long = copy.deepcopy(result)
        too_long["hits"][0].update(length=1, steps=[graph.step("loop", "+")])
        self.assertEqual(replay(graph, too_long), 1)
        with self.assertRaisesRegex(ValueError, "minimum lengths"):
            replay(graph, too_long, audit=True)
        result["hits"] = []
        with self.assertRaisesRegex(ValueError, "endpoint set"):
            replay(graph, result, audit=True)

    def test_diff_checks_changed_and_removed_paths(self):
        before = tiny([("old", "A", "r", "B"), ("exit", "A", "r", "D")])
        after = tiny([("new", "A", "r", "B"), ("arrive", "A", "r", "C")])
        changes = compare(issue(before, "A", "r"), issue(after, "A", "r"))
        self.assertEqual([(d["node"], d["change"]) for d in changes],
                         [("B", "changed"), ("C", "added"), ("D", "removed")])
        with self.assertRaisesRegex(ValueError, "identical start"):
            compare(issue(before, "A", "r"), issue(after, "B", "r"))
        with self.assertRaisesRegex(ValueError, "fingerprint"):
            replay(after, issue(before, "A", "r"))

    def test_cli_recover(self):
        graph = str(HERE / "examples" / "catalogue.json")
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            target = Path(tmp) / "result.json"
            args = ["query", graph, "xml98"]
            self.assertEqual(main(args + ["^", "-o", str(target)]), 2)
            self.assertFalse(target.exists())
            self.assertEqual(main(args + ["(^priorEdition)*/editor", "-o", str(target)]), 0)
            original = target.read_bytes()
            self.assertEqual(main(args + ["(", "-o", str(target)]), 2)
            self.assertEqual(target.read_bytes(), original)
            self.assertEqual(main(["replay", graph, str(target), "--audit", "--sources"]), 0)
            self.assertEqual(main(args + ["editor", "-o", graph]), 2)

    def test_seeded_differential(self):
        rng = random.Random(46315)
        def expression(depth):
            if depth == 0 or rng.random() < 0.25:
                return rng.choice(["p", "q", "missing"])
            op = rng.choice(["/", "|", "*", "+", "?", "^"])
            a = expression(depth - 1)
            if op in ("/", "|"):
                return f"({a}{op}{expression(depth-1)})"
            return f"^({a})" if op == "^" else f"({a}){op}"
        for _ in range(30):
            graph = tiny([(str(i), rng.choice("ABCD"), rng.choice("pq"), rng.choice("ABCD"))
                          for i in range(12)])
            for _ in range(20):
                expr = expression(4)
                tree = parse(expr)
                costs, endpoints = distances(graph, tree), reachable(graph, tree)
                for start in graph.nodes:
                    with self.subTest(expr=expr, start=start):
                        result = issue(graph, start, expr)
                        actual = {h["node"]: h["length"] for h in result["hits"]}
                        self.assertEqual(actual.keys(), endpoints[start])
                        self.assertEqual(actual, costs[start])
                        replay(graph, result)


if __name__ == "__main__":
    unittest.main(verbosity=2)

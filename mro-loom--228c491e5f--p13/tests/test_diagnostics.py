import io
import json
import subprocess
import sys
from pathlib import Path
import unittest

from loom import InputError, analyze, compare, graph, read_graph

ROOT = Path(__file__).resolve().parents[1]


class Diagnostics(unittest.TestCase):
    def test_supports_three_way_constraint_loop(self):
        classes = graph({"classes": {"A": [], "B": [], "C": [], "AB": ["A", "B"],
                                     "BC": ["B", "C"], "CA": ["C", "A"], "Bad": ["AB", "BC", "CA"]}})
        r = analyze(classes, "Bad", trace=True)
        edges = r["precedence_cycle"]
        self.assertEqual(len(edges), 3)
        for i, edge in enumerate(edges):
            self.assertEqual(edge["after"], edges[(i + 1) % len(edges)]["before"])
            row = r["remaining"][edge["row"]]
            self.assertLess(row.index(edge["before"]), row.index(edge["after"]))

    def test_shared_ancestor_explained_once(self):
        with (ROOT / "examples/stream.json").open() as stream:
            classes = read_graph(stream)
        result = analyze(classes, "Writer", all_merges=True)
        nodes = [t["class"] for t in result["ancestor_traces"]]
        self.assertEqual(nodes, ["object", "Store", "Audit", "Compress"])
        self.assertEqual(result["trace"]["class"], "Writer")

    def test_descendant_of_failure_traces_cause(self):
        with (ROOT / "examples/conflict.json").open() as stream:
            decl = json.load(stream)
        decl["classes"]["Child"] = ["Writer"]
        result = analyze(graph(decl), "Child", all_merges=True)
        self.assertEqual(result["target"], "Child")
        self.assertEqual(result["trace"]["class"], "Writer")
        self.assertNotIn("Writer", [t["class"] for t in result["ancestor_traces"]])

    def test_query_identifiers(self):
        classes = graph({"classes": {"Writer": []}})
        with self.assertRaises(InputError):
            analyze(classes, "Writer", "Writer.write")
        with self.assertRaises(InputError):
            analyze(classes, "Writer/Other")
        self.assertIsNone(analyze(classes, "Writer", "absent")["owner"])
        self.assertFalse(analyze(classes, "Missing")["ok"])

    def test_long_chain(self):
        size = 1800
        classes = graph({"classes": {f"T{i}": [f"T{i-1}"] if i else [] for i in range(size)}})
        result = analyze(classes, f"T{size-1}")
        self.assertEqual(result["order"], [f"T{i}" for i in reversed(range(size))] + ["object"])

    def test_duplicate_keys_and_conflicts_in_other_components(self):
        with self.assertRaises(InputError):
            read_graph(io.StringIO('{"classes": {"A": [], "A": []}}'))
        classes = graph({"classes": {"A": [], "Bad": ["Bad"]}})
        self.assertTrue(analyze(classes, "A")["ok"])

    def test_removed_and_added_in_diff(self):
        a = graph({"classes": {"Parent": [], "Child": ["Parent"]}})
        b = graph({"classes": {"Swap": [], "Child": ["Swap"]}})
        diff = compare(analyze(a, "Child"), analyze(b, "Child"))
        self.assertEqual((diff["removed"], diff["added"]), (["Parent"], ["Swap"]))

    def test_cli_stdin_full_trace(self):
        r = self.cli("inspect", "-", "A", "--all-merges", "--json", data='{"classes":{"A":[]}}')
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout)["ancestor_traces"][0]["class"], "object")

    def test_cli_conflict_and_syntax_exit_codes(self):
        r = self.cli("inspect", "examples/conflict.json", "Writer", "--json")
        self.assertEqual(r.returncode, 1)
        self.assertEqual(json.loads(r.stdout)["kind"], "precedence-conflict")
        for data in ('missing brace', '{"classes":{"A":10}}', "[" * 2200 + "]" * 2200):
            r = self.cli("inspect", "-", "A", data=data)
            self.assertEqual(r.returncode, 2, r.stderr)
            self.assertNotIn("Traceback", r.stderr)

    def test_cli_diff_error_to_valid(self):
        r = self.cli("diff", "examples/conflict.json", "examples/stream.json", "Writer", "--json")
        self.assertEqual(r.returncode, 1)
        d = json.loads(r.stdout)
        self.assertFalse(d["before"]["ok"])
        self.assertTrue(d["after"]["ok"])

    @staticmethod
    def cli(*args, data=""):
        return subprocess.run([sys.executable, "-B", "mro_loom.py", *args], cwd=ROOT,
                              input=data, capture_output=True, text=True)

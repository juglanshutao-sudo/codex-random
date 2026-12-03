from itertools import combinations
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from certificate import verify
from elimination import decomposition, exact_trace, trace
from formats import Graph, parse_graph

ROOT = Path(__file__).resolve().parents[1]


class WidthTests(unittest.TestCase):
    def answer(self, n, edges, expected):
        graph = Graph(n, tuple(edges))
        run = exact_trace(graph)
        self.assertEqual(run["width"], expected)
        for result in (run, trace(graph), trace(graph, list(range(1, n + 1)))):
            self.assertGreaterEqual(result["width"], expected)
            self.assertEqual(verify(graph, decomposition(graph, result))["width"], result["width"])

    def test_families(self):
        for n in range(2, 9):
            path = [(i, i + 1) for i in range(1, n)]
            self.answer(n, path, 1)
            self.answer(n, combinations(range(1, n + 1), 2), n - 1)
            if n >= 3:
                self.answer(n, path + [(n, 1)], 2)

    def test_isolates_and_components(self):
        self.answer(0, [], -1)
        self.answer(5, [], 0)
        self.answer(8, [(1, 2), (2, 3), (1, 3), (4, 5)], 2)

    def test_pace_path(self):
        graph = parse_graph((ROOT / "examples/pace-path.gr").read_text())
        self.assertEqual(verify(graph, (ROOT / "examples/pace-path.td").read_text())["width"], 2)
        self.assertEqual(exact_trace(graph)["width"], 1)

    def test_loop_parallel_comments(self):
        graph = parse_graph("comment allowed anywhere\np tw 3 4\n1 1\n2 1\nc x\n1 2\n3 3")
        self.assertEqual(len(graph.records), 4)
        self.assertEqual(verify(graph, decomposition(graph, exact_trace(graph)))["width"], 1)


class InvalidTests(unittest.TestCase):
    def test_bad_graphs(self):
        for text in ["", "p tw 2 1", "p tw 2 1\n0 2", "p tw -1 0", "p tw 2 0\n\n",
                     "1 2\np tw 2 1", "p tw 2 0\np tw 2 0", "p tw 2 1\n1 1.5"]:
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_graph(text)

    def test_bad_order(self):
        for order in [[1], [1, 1], [2, 3]]:
            with self.assertRaisesRegex(ValueError, "exactly once"):
                trace(Graph(2, ()), order)

    def test_tampered_certificates(self):
        tests = [
            (Graph(2, ((1, 2),)), "s td 2 1 2\nb 1 1\nb 2 2\n1 2", "edge 1 2 is missing"),
            (Graph(3, ()), "s td 3 2 3\nb 1 1 2\nb 2 2\nb 3 1 3\n1 2\n2 3", "intersection fails for vertex 1"),
            (Graph(1, ()), "s td 1 2 1\nb 1 1", "declared max bag size 2"),
            (Graph(1, ()), "s td 1 0 1\nb 1", "vertex 1 is missing"),
            (Graph(0, ()), "s td 4 0 0\nb 1\nb 2\nb 3\nb 4\n1 2\n2 3\n1 3", "one tree"),
            (Graph(0, ()), "s td 2 0 0\nb 1\nb 1", "duplicate bag"),
            (Graph(0, ()), "s td 2 0 0\nb 1\nb 2\n2 1", "invalid or duplicate tree edge"),
        ]
        for graph, td, diagnostic in tests:
            with self.subTest(diagnostic=diagnostic), self.assertRaisesRegex(ValueError, diagnostic):
                verify(graph, td)


class CliTests(unittest.TestCase):
    def cli(self, *args, data=None):
        return subprocess.run([sys.executable, str(ROOT / "bags.py"), *args],
                              input=data, capture_output=True, text=True)

    def test_stdin_roundtrip(self):
        for method, width in [("given", 3), ("exact", 2), ("min-fill", 2)]:
            graph = ROOT / "examples/bridges.gr"
            result = self.cli("solve", "-", "--order", "1,2,3,4", "--method", method,
                              "--format", "td", data=graph.read_text())
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(verify(parse_graph(graph.read_text()), result.stdout)["width"], width)
            self.assertEqual(self.cli("check", graph, "-", data=result.stdout).returncode, 0)

    def test_budgets(self):
        chain = "p tw 17 16\n" + "\n".join(f"{u} {u+1}" for u in range(1, 17))
        result = self.cli("solve", "-", data=chain)
        self.assertEqual(result.returncode, 2)
        self.assertIn("--method min-fill", result.stderr)
        self.assertEqual(self.cli("solve", "-", "--method", "min-fill", data=chain).returncode, 0)
        self.assertEqual(self.cli("solve", "-", data="p tw 100 0").returncode, 0)
        self.assertEqual(self.cli("solve", "-", "--method", "min-fill", data="p tw 101 0").returncode, 2)

    def test_input_protection(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "graph.gr"
            path.write_text("p tw 1 0")
            result = self.cli("solve", path, "--td", path)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(path.read_text(), "p tw 1 0")
            self.assertEqual(self.cli("solve", path, "--method", "given").returncode, 2)

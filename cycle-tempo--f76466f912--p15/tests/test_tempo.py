"""Regression cases and independent tiny-graph cycle enumeration."""
import copy
from fractions import Fraction
from pathlib import Path
import random
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from graph_model import DataError, parse_graph, read_json
from solver import solve
from proof import verify


def make(n, triples):
    return parse_graph({"nodes": [str(i) for i in range(n)],
                        "edges": [{"id": str(i), "from": str(u), "to": str(v), "weight": w}
                                  for i, (u, v, w) in enumerate(triples)]})


def enumerate_means(graph):
    # Enumerate simple directed circuits once per rotation, including parallel choices.
    outgoing = [[] for _ in graph.nodes]
    for e in graph.edges:
        outgoing[e.src].append(e)
    means = []

    def extend(start, u, seen, weight):
        for e in outgoing[u]:
            new_weight = weight + e.weight
            if e.dst == start:
                means.append(Fraction(new_weight, len(seen)))
            elif e.dst > start and e.dst not in seen:
                extend(start, e.dst, seen | {e.dst}, new_weight)

    for start in range(len(outgoing)):
        extend(start, start, {start}, 0)
    return means


def exact(cert):
    return Fraction(cert["mean"]["numerator"], cert["mean"]["denominator"])


class TempoTests(unittest.TestCase):
    def test_random_circuit_oracle(self):
        rng = random.Random(154615)
        for n in range(2, 8):
            for case in range(75):
                with self.subTest(n=n, case=case):
                    triples = [(i, (i+1) % n, rng.randint(-11, 11)) for i in range(n)]
                    triples += [(rng.randrange(n), rng.randrange(n), rng.randint(-11, 11))
                                for _ in range(rng.randrange(2*n+1))]
                    rng.shuffle(triples)
                    g = make(n, triples)
                    cert = solve(g)
                    self.assertEqual(max(enumerate_means(g)), exact(cert))
                    verify(g, cert)

    def test_one_vertex_negative_and_parallel(self):
        g = make(1, [(0, 0, -7), (0, 0, -3)])
        c = solve(g)
        self.assertEqual((-3, ["1"]), (exact(c), c["cycle"]))
        verify(g, c)

    def test_period_and_big_integers(self):
        w = 2**100
        g = make(3, [(0, 1, w+1), (1, 2, -w), (2, 0, -3)])
        c = solve(g)
        self.assertEqual(Fraction(-2, 3), exact(c))
        verify(g, c)

    def test_tight_dead_end_precedes_two_parallel_optima(self):
        g = make(3, [(0, 1, 4), (1, 2, 4), (2, 0, -10), (0, 0, 4), (0, 0, 4)])
        c = solve(g)
        self.assertEqual(Fraction(4), exact(c))
        self.assertIn(c["cycle"], [["3"], ["4"]])
        self.assertEqual(len(set(c["potential"].values())), 1)
        verify(g, c)

    def test_invalid_certificates(self):
        g = parse_graph(read_json(ROOT / "examples/inspection-cell.json"))
        c = solve(g)
        for field, invalid, msg in [
                ("cycle", ["quick-poll", "camera-ready"], "lower bound"),
                ("cycle", ["stroke"], "closed walk"),
                ("cycle", ["nonexistent"], "unknown cycle edge"),
                ("cycle", ["acquire", "camera-ready"]*2, "repeats a vertex"),
                ("potential", dict(c["potential"], press=-10), "upper bound fails on edge 'stroke'"),
                ("potential", dict(c["potential"], feed=True), "one integer"),
                ("mean", {"numerator": 26, "denominator": 4}, "reduced fraction"),
                ("mean", {"numerator": 13, "denominator": 0}, "reduced fraction")]:
            with self.subTest(msg=msg):
                bad = copy.deepcopy(c)
                bad[field] = invalid
                with self.assertRaisesRegex(DataError, msg):
                    verify(g, bad)
        with self.assertRaisesRegex(DataError, "fingerprint"):
            verify(g.changed("acquire", 5), c)

    def test_reordered_graph_verifies(self):
        obj = read_json(ROOT / "examples/inspection-cell.json")
        c = solve(parse_graph(obj))
        obj["nodes"].reverse()
        obj["edges"].reverse()
        verify(parse_graph(obj), c)

    def test_input_failures(self):
        for nodes, edges, msg in [
                (["A"], [], "one edge"),
                (["A", "A"], [], "duplicate node"),
                (["A", "B"], [{"id":"p","from":"A","to":"B","weight":0}], "strongly connected"),
                (["A"], [{"id":"p","from":"A","to":"X","weight":0}], "unknown endpoint"),
                (["A"], [{"id":"p","from":"A","to":"A","weight":True}], "JSON integer"),
                (["A"], [{"id":"p","from":"A","to":"A","weight":0}]*2, "duplicate edge")]:
            with self.subTest(msg=msg), self.assertRaisesRegex(DataError, msg):
                parse_graph(dict(nodes=nodes, edges=edges))

    def test_cli_workflow(self):
        def run(*args, data=None):
            return subprocess.run([sys.executable, "-B", *args], cwd=ROOT, input=data,
                                  text=True, capture_output=True, check=False)
        source = "examples/inspection-cell.json"
        generated = run("tempo.py", "solve", source, "--json")
        self.assertEqual(0, generated.returncode, generated.stderr)
        checked = run("proof.py", source, "-", data=generated.stdout)
        self.assertEqual(0, checked.returncode, checked.stderr)
        self.assertIn("inequalities=6", checked.stdout)
        altered = generated.stdout.replace('"press": 3', '"press": -10')
        bad = run("proof.py", source, "-", data=altered)
        self.assertEqual(2, bad.returncode)
        self.assertIn("upper bound fails", bad.stderr)
        changed = run("tempo.py", "compare", source, "acquire", "5")
        self.assertIn("Period change: -5/6", changed.stdout)
        self.assertIn("17/3", changed.stdout)
        self.assertEqual(0, changed.returncode)
        missing = run("tempo.py", "compare", source, "missing", "5")
        self.assertEqual(2, missing.returncode)
        dup = run("tempo.py", "solve", "-", data='{"nodes":[],"nodes":[]}')
        self.assertEqual(2, dup.returncode)
        self.assertIn("duplicate JSON key", dup.stderr)


if __name__ == "__main__":
    unittest.main()

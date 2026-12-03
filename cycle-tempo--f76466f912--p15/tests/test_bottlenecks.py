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
from proof import verify_budget
from bottlenecks import critical_families, edge_budget


def circuits(graph):
    """Exhaust every simple cycle by its least vertex, retaining edge identity."""
    outgoing = [[] for _ in graph.nodes]
    for edge in graph.edges:
        outgoing[edge.src].append(edge)
    for start in range(len(outgoing)):
        stack = [(start, {start}, ())]
        while stack:
            u, vertices, path = stack.pop()
            for edge in outgoing[u]:
                extended = path + (edge,)
                if edge.dst == start:
                    yield extended
                elif edge.dst > start and edge.dst not in vertices:
                    stack.append((edge.dst, vertices | {edge.dst}, extended))


class BottleneckTests(unittest.TestCase):
    def test_parallel_ties_and_intercomponent_tight_bridges(self):
        graph = parse_graph(read_json(ROOT / "examples/twin-feedback.json"))
        base = solve(graph)
        report = critical_families(graph, base)
        self.assertEqual([{"nodes": ["infeed", "sensor"], "edges": ["ack", "sample-A", "sample-B"]},
                          {"nodes": ["press"], "edges": ["fixture"]}], report["families"])
        self.assertEqual(["enable", "send"], report["tight_between_components"])
        for eid in ["sample-A", "sample-B", "ack", "fixture"]:
            self.assertEqual("0", edge_budget(graph, base, eid)["headroom"])
        for eid in ["enable", "send"]:
            self.assertEqual("4", edge_budget(graph, base, eid)["headroom"])

    def test_exact_threshold_and_strict_failure_cli(self):
        g = "examples/inspection-cell.json"
        def run(*args, data=None):
            return subprocess.run([sys.executable, "-B", *args], cwd=ROOT, input=data,
                                  capture_output=True, text=True, check=False)
        budget = run("tempo.py", "budget", g, "stroke", "--json")
        self.assertEqual(0, budget.returncode, budget.stderr)
        checked = run("proof.py", g, "-", data=budget.stdout)
        self.assertEqual(0, checked.returncode, checked.stderr)
        self.assertIn("limit=21/2 first_breach=11 witness_mean=20/3", checked.stdout)
        for w, delta in [("10", "0"), ("11", "1/6")]:
            updated = run("tempo.py", "compare", g, "stroke", w)
            self.assertEqual(0, updated.returncode, updated.stderr)
            self.assertIn(f"Period change: {delta} ", updated.stdout)

    def test_tampered_budget_certificates(self):
        g = parse_graph(read_json(ROOT / "examples/inspection-cell.json"))
        report = edge_budget(g, solve(g), "stroke")
        for field, invalid in [("first_breaching_integer", 10), ("max_safe_integer", True),
                               ("return_path", ["interlock"]), ("return_path", []),
                               ("distances", dict(report["distances"], feed=20)),
                               ("distances", dict(report["distances"], press=1)),
                               ("weight_limit", "11"), ("headroom", "5"),
                               ("first_breach_witness_mean", "13/2")]:
            with self.subTest(field=field), self.assertRaises(DataError):
                forged = copy.deepcopy(report)
                forged[field] = invalid
                verify_budget(g, forged)

    def test_independent_cycle_oracle_for_all_edges(self):
        rng = random.Random(151503)
        for n in range(1, 8):
            for sample in range(18):
                rows = [(i, (i+1) % n, rng.randint(-6, 6)) for i in range(n)]
                rows.extend((rng.randrange(n), rng.randrange(n), rng.randint(-6, 6))
                            for _ in range(rng.randrange(2*n+1)))
                g = parse_graph({"nodes": list(map(str, range(n))),
                                 "edges": [{"id": str(i), "from": str(u), "to": str(v), "weight": w}
                                           for i, (u, v, w) in enumerate(rows)]})
                loops = [(path, sum(e.weight for e in path)) for path in circuits(g)]
                exact = max(Fraction(w, len(p)) for p, w in loops)
                optimum_ids = {e.id for p, w in loops if Fraction(w, len(p)) == exact for e in p}
                base = solve(g)
                families = critical_families(g, base)["families"]
                self.assertEqual(optimum_ids, {eid for family in families for eid in family["edges"]})
                for edge in g.edges:
                    with self.subTest(n=n, sample=sample, edge=edge.id):
                        limit = min(exact*len(p)-(w-edge.weight) for p, w in loops if edge in p)
                        report = edge_budget(g, base, edge.id)
                        self.assertEqual(str(limit), report["weight_limit"])
                        self.assertEqual(edge.id in optimum_ids, report["headroom"] == "0")
                        verify_budget(g, report)
                        safe = report["max_safe_integer"]
                        for new in (safe, safe+1):
                            actual = max(Fraction(w + (new-edge.weight if edge in p else 0), len(p))
                                         for p, w in loops)
                            self.assertEqual(actual == exact, new == safe)
                            self.assertGreaterEqual(actual, exact)

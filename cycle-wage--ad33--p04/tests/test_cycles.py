import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from fractions import Fraction
from experiments.baseline import enumerate_minimum
from experiments.challenges import cases, counterexamples
from graph_io import Edge, Graph, graph_from_json, read_json
from solve import solve
from verify import check

ROOT = Path(__file__).resolve().parents[1]


class Cycles(unittest.TestCase):
    def sample(self, name):
        return graph_from_json(read_json(ROOT / "examples" / (name + ".json")))

    def test_tied_witnesses_and_potential_invariance(self):
        graph = self.sample("multigraph")
        c, counts = solve(graph)
        self.assertEqual(c["mean"], [-3, 2])
        self.assertEqual(counts["cyclic_scc_count"], 2)
        for witness in (["return", "out-cheap"], ["forward", "back"]):
            self.assertTrue(check(graph, {**c, "cycle": witness,
                                  "potential": [x + 10**80 for x in c["potential"]]})["valid"])
        self.assertEqual(enumerate_minimum(graph), (Fraction(-3, 2), 4))

    def test_certified_dag_empty_and_deep(self):
        for g in (Graph(0, ()), self.sample("dag"), Graph(4001, tuple(
                Edge(str(i), i, i+1, -2) for i in range(4000)))):
            cert, counts = solve(g)
            self.assertEqual(check(g, cert)["status"], "acyclic")
            self.assertEqual(counts["dp_scans"], 0)

    def test_one_vertex_parallel_loops(self):
        graph = Graph(1, (Edge("plus", 0, 0, 3), Edge("minus", 0, 0, -2)))
        cert, _ = solve(graph)
        self.assertEqual(check(graph, cert)["mean"], [-2, 1])
        self.assertEqual(cert["cycle"], ["minus"])
        self.assertEqual(cert["slack"], {"plus": 5, "minus": 0})

    def test_sparse_periodic_exact_lengths(self):
        graph = Graph(5, tuple(Edge(str(i), i, (i+1) % 5, i*i) for i in range(5)))
        cert, _ = solve(graph)
        self.assertEqual(check(graph, cert)["mean"], [6, 1])

    def test_adversarial_witnesses(self):
        for tag, graph, cert in cases():
            with self.subTest(case=tag), self.assertRaises(ValueError):
                check(graph, cert)
        self.assertEqual(len(counterexamples()["rejected"]), 16)

    def test_graph_validation(self):
        for obj in ({"n": True, "edges": []}, {"n": -1, "edges": []},
                    {"n": 1, "edges": [{"id": "", "u": 0, "v": 0, "w": 0}]},
                    {"n": 1, "edges": [{"id": "e", "u": 0, "v": 1, "w": 0}]},
                    {"n": 1, "edges": [{"id": "e", "u": 0, "v": 0, "w": True}]},
                    read_json(ROOT / "examples/invalid.json")):
            with self.subTest(obj=obj), self.assertRaises(ValueError):
                graph_from_json(obj)

    def test_clean_cli_and_isolated_verifier(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as scratch:
            tmp = Path(scratch)
            graph = ROOT / "examples" / "near-tie.json"
            def run(script, *args):
                return subprocess.run([sys.executable, "-B", script, *args], cwd=tmp,
                                      capture_output=True, text=True, timeout=10)
            solved = run(ROOT / "solve.py", graph, "--stats")
            self.assertEqual(solved.returncode, 0, solved.stderr)
            self.assertIn("dp_updates", json.loads(solved.stderr))
            (tmp / "cert.json").write_text(solved.stdout, encoding="utf8")
            for name in ("graph_io.py", "verify.py"):
                shutil.copy(ROOT / name, tmp / name)
            verified = run("verify.py", graph, "cert.json")
            self.assertEqual(verified.returncode, 0, verified.stderr)
            self.assertEqual(json.loads(verified.stdout)["mean"], [36028797018963969, 2])
            self.assertEqual(run(ROOT / "solve.py", ROOT / "examples/invalid.json").returncode, 2)
            (tmp / "cert.json").write_text('{"status":"x","status":"y"}', encoding="utf8")
            invalid = run("verify.py", graph, "cert.json")
            self.assertEqual(invalid.returncode, 1)
            self.assertIn("重复", json.loads(invalid.stderr)["error"])


if __name__ == "__main__":
    unittest.main()

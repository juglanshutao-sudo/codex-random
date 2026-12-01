"""Acceptance: hand oracles, invalid-input probes, CLI and deterministic evidence regeneration."""
import json
import subprocess
import sys
import tempfile
import unittest
from itertools import permutations
from pathlib import Path

sys.dont_write_bytecode = True
from experiment import generate, run
from issue_clock import analyze
from machine import MIXED, UNIT, validate
from oracle import exact
from replay import replay

ROOT = Path(__file__).resolve().parent
WITNESS = json.loads((ROOT / "examples/tradeoff.json").read_text())["nodes"]
ROOT_NODE = {"op": "const", "args": [], "value": 3}
MUL = {"op": "mul", "args": [0, 0]}


class Acceptance(unittest.TestCase):
    def test_trailing_latency(self):
        graph = [ROOT_NODE, ROOT_NODE.copy(), MUL]
        report = analyze(graph, MIXED, 2, True)
        self.assertEqual(report["exact"]["orders"], 3)
        row = report["schedules"]["critical"]
        self.assertEqual((row["makespan"], row["peak"], row["trailing_stalls"]), (5, 1, 2))

    def test_readiness_and_shared_operand(self):
        graph = [ROOT_NODE, MUL, {"op": "add", "args": [1, 1]}]
        report = analyze(graph, MIXED, 2)
        row = report["schedules"]["source"]
        self.assertEqual([v["issue"] for v in row["events"]], [0, 1, 5])
        self.assertEqual([v["live_after"] for v in row["events"]], [1, 1, 0])
        self.assertEqual(row["outputs"], {"2": 18})

    def test_wraparound(self):
        graph = [dict(ROOT_NODE, value=2**32 - 1), MUL, {"op": "add", "args": [0, 1]}]
        row = analyze(graph, MIXED, 2)["schedules"]["pressure"]
        self.assertEqual(row["outputs"], {"2": 0})

    def test_invalid_inputs(self):
        for graph in ([], [{"op": "add", "args": [0, 1]}], [ROOT_NODE, dict(MUL, args=[False, 0])],
                      [dict(ROOT_NODE, value=None)], [dict(ROOT_NODE, op="store")], [dict(MUL, args=[])]):
            with self.subTest(graph=graph), self.assertRaises(ValueError):
                validate(graph, UNIT, 2)
        for latency, budget in ((dict(UNIT, mul=0), 2), ({"add": 1}, 2), (UNIT, -1), (UNIT, False)):
            with self.assertRaises(ValueError):
                validate([ROOT_NODE], latency, budget)

    def test_corrupt_schedule_rejected(self):
        graph = [ROOT_NODE, MUL, {"op": "xor", "args": [1, 0]}]
        for trace in ([(0, 0)], [(0, 0), (1, 1), (2, 2)], [(0, 0), (1, 0), (2, 5)],
                      [(0, 0), (1, 1), (1, 5)], [(3, 0), (1, 1), (2, 5)]):
            with self.subTest(trace=trace), self.assertRaises(ValueError):
                replay(graph, MIXED, trace, 2)

    def test_known_frontier_and_ties(self):
        for graph, expected in (([ROOT_NODE], (1, 0)), ([ROOT_NODE, MUL], (5, 1))):
            ref = exact(graph, MIXED)
            self.assertEqual(ref["orders"], 1)
            self.assertEqual([(p["makespan"], p["peak"]) for p in ref["frontier"]], [expected])
        ref = exact(WITNESS, MIXED)
        self.assertEqual(ref["orders"], 38)
        self.assertEqual([(p["makespan"], p["peak"]) for p in ref["frontier"]], [(9, 4), (11, 3)])
        self.assertEqual(exact([ROOT_NODE] * 5, UNIT)["orders"], 120)

    def test_independent_permutation_oracle(self):
        # Reject invalid permutations, compute earliest time by fixed order, then
        # obtain pressure directly by crossing the cut between two index slices.
        for seed in range(6):
            graph = generate("random", seed, 6)
            edges = {(a, i) for i, node in enumerate(graph) for a in node["args"]}
            outcomes = set()
            count = 0
            for order in permutations(range(6)):
                positions = {v: i for i, v in enumerate(order)}
                if any(positions[a] >= positions[b] for a, b in edges):
                    continue
                count += 1
                next_cycle = 0
                done = {}
                peak = 0
                for cut, v in enumerate(order, 1):
                    start = max([next_cycle] + [done[p] for p in graph[v]["args"]])
                    next_cycle = start + 1
                    done[v] = start + MIXED[graph[v]["op"]]
                    peak = max(peak, len({a for a, b in edges if a in order[:cut] and b in order[cut:]}))
                outcomes.add((max(done.values()), peak))
            frontier = {p for p in outcomes if not any(q != p and q[0] <= p[0] and q[1] <= p[1] for q in outcomes)}
            ref = exact(graph, MIXED)
            self.assertEqual(count, ref["orders"])
            self.assertEqual(frontier, {(p["makespan"], p["peak"]) for p in ref["frontier"]})

    def test_cli(self):
        cmd = [sys.executable, "-B", str(ROOT / "issue_clock.py"), str(ROOT / "examples/tradeoff.json")]
        result = subprocess.run(cmd + ["--exact", "--json"], capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(result.stdout)["exact"]["orders"], 38)
        custom = subprocess.run(cmd + ["--latencies", json.dumps(dict(UNIT, xor=3)), "--json"],
                                capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(custom.stdout)["latencies"]["xor"], 3)
        invalid = subprocess.run(cmd + ["--budget", "-2"], capture_output=True, text=True)
        self.assertEqual(invalid.returncode, 2)

    def test_exact_limit(self):
        with self.assertRaisesRegex(ValueError, "up to 8"):
            analyze([ROOT_NODE] * 9, UNIT, 2, True)

    def test_regenerate_evidence(self):
        with tempfile.TemporaryDirectory(prefix="issue-clock-") as directory:
            out = Path(directory)
            summary = run(out)
            self.assertEqual((summary["graph_count"], summary["policy_rows"], summary["primary_graphs"]),
                             (180, 2880, 90))
            for path in sorted(out.iterdir()):
                with self.subTest(file=path.name):
                    self.assertEqual(path.read_bytes(), (ROOT / "evidence" / path.name).read_bytes())


if __name__ == "__main__":
    unittest.main(verbosity=2)

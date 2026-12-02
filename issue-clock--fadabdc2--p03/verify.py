"""Acceptance: hand oracles, invalid-input probes, CLI and deterministic evidence regeneration."""
import csv
import json
from copy import deepcopy
import subprocess
import sys
import tempfile
import unittest
from itertools import permutations
from pathlib import Path

sys.dont_write_bytecode = True
from experiment import generate, run
from frontier_audit import audit
from hard_budget import solve, verify_certificate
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

    def test_review_decomposition(self):
        rows = audit(ROOT / "evidence")
        self.assertEqual(len(rows), 7)
        self.assertEqual(sum(r["both_on_frontier"] for r in rows), 5)
        self.assertEqual(sum(r["necessary_cycles"] > 0 for r in rows), 6)
        self.assertEqual(sum(r["pressure_heuristic_regret"] for r in rows), 2)
        for row in rows:
            gain = row["pressure_cycles"] - row["critical_cycles"]
            self.assertEqual(gain, row["necessary_cycles"] + row["pressure_heuristic_regret"] - row["critical_time_regret"])
        with (ROOT / "evidence" / "penalties.csv").open() as f:
            self.assertEqual([{k: str(v) for k, v in row.items()} for row in rows], list(csv.DictReader(f)))

    def test_hard_caps_and_certificates(self):
        rule = json.loads((ROOT / "examples/shared-unit.json").read_text())
        for cap, resources, filename in [(2, {}, "infeasible-cap2.json"), (3, rule, "shared-unit-cap3.json")]:
            cert = solve(WITNESS, MIXED, cap, resources)
            self.assertEqual(cert, json.loads((ROOT / "evidence" / filename).read_text()))
            self.assertEqual(verify_certificate(WITNESS, MIXED, cap, resources, cert), 38)
        self.assertEqual(solve(WITNESS, MIXED, 3, {})["schedule"]["makespan"], 11)
        self.assertEqual(solve(WITNESS, MIXED, 4, {})["schedule"]["makespan"], 9)
        self.assertEqual(solve(WITNESS, MIXED, 3, rule)["schedule"]["makespan"], 19)
        for cap in (0, 1):
            cert = solve([ROOT_NODE], UNIT, cap, {})
            self.assertEqual(verify_certificate([ROOT_NODE], UNIT, cap, {}, cert), 1)
            self.assertEqual(cert["schedule"]["peak"], 0)

    def test_resource_constraints_and_tampering(self):
        # Three independent sinks share two overlapping units. A four-cycle gap
        # between constants forces issues 0, 4 and 8; latency one retires at 9.
        graph = [ROOT_NODE] * 3
        resources = {"single": {"ops": ["const"], "gap": 2}, "port": {"ops": ["const", "mul"], "gap": 4}}
        cert = solve(graph, UNIT, 0, resources)
        self.assertEqual(cert["schedule"]["makespan"], 9)
        self.assertEqual(verify_certificate(graph, UNIT, 0, resources, cert), 6)
        for field, value in [("minimum_peak", 1), ("status", "infeasible"), ("legal_orders", 5), ("legal_orders", True)]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                verify_certificate(graph, UNIT, 0, resources, dict(cert, **{field: value}))
        for field, value in [("issue", 0), ("finish", 0), ("live_after", 1)]:
            broken = deepcopy(cert)
            broken["schedule"]["events"][1][field] = value
            with self.assertRaises(ValueError):
                verify_certificate(graph, UNIT, 0, resources, broken)
        with self.assertRaisesRegex(ValueError, "different format, graph or query"):
            verify_certificate(graph, UNIT, 1, resources, cert)
        for bad in ({"port": {"ops": ["const"], "gap": 0}}, {"port": {"ops": ["?", "mul"], "gap": 1}}, []):
            with self.assertRaises(ValueError):
                solve(graph, UNIT, 0, bad)

    def test_query_entry_points(self):
        base = [sys.executable, "-B", str(ROOT / "issue_clock.py")]
        graph = str(ROOT / "examples/tradeoff.json")
        command = base + ["check", graph, str(ROOT / "evidence/shared-unit-cap3.json"), "--cap", "3",
                          "--resources", str(ROOT / "examples/shared-unit.json")]
        checked = subprocess.run(command, capture_output=True, text=True, check=True)
        self.assertIn("Verified optimal", checked.stdout)
        refused = subprocess.run(command[:-2], capture_output=True, text=True)
        self.assertNotEqual(refused.returncode, 0)
        query = subprocess.run(base + ["query", graph, "--cap", "2"], capture_output=True, text=True, check=True)
        self.assertIn("Minimum achievable peak 3", query.stdout)

    def test_shared_units_against_independent_checker(self):
        units = {"port": {"ops": ["add", "mul"], "gap": 2}, "mult": {"ops": ["mul"], "gap": 5}}
        for seed in range(8):
            graph = generate("random", seed, 6)
            for cap in (1, 2, 3):
                cert = solve(graph, MIXED, cap, units)
                verify_certificate(graph, MIXED, cap, units, cert)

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

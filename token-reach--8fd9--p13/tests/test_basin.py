import json
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path

from test_oracle import finite_oracle, random_model
from test_workflow import ROOT, cli
from tokenreach.model import Net

try:
    from tokenreach.basin import build_basin, check_basin
except ImportError:
    build_basin = check_basin = None


def graph_oracle(state, relation, included):
    # Explicit positive-length transitive closure; a reachable diagonal is a cycle.
    reachable = {s: {d for _, d in relation[s] if d in included} for s in included}
    for mid in included:
        for s in included:
            if mid in reachable[s]:
                reachable[s] |= reachable[mid]
    accessible = reachable[state] | {state}
    dead = any(not relation[s] for s in accessible)
    cycle = any(s in reachable[s] for s in accessible)
    boundary = any(d not in included for s in accessible for _, d in relation[s])
    if cycle and dead:
        return "escapable"
    if boundary:
        return "unknown"
    return "inevitable" if dead else "safe"


class Basins(unittest.TestCase):
    def test_finite_oracle_and_partial_closure(self):
        self.assertIsNotNone(build_basin)
        for seed in range(32):
            model = random_model(seed)
            _, relation = finite_oracle(model)
            for budget in [4, 1000]:
                with self.subTest(seed=seed, budget=budget):
                    doc = build_basin(Net.load(model), max_states=budget)
                    nodes = [tuple(n["marking"]) for n in doc["nodes"]]
                    facts = doc["analysis"]["states"]
                    for s, row in zip(nodes, facts):
                        self.assertEqual(row["class"], graph_oracle(s, relation, set(nodes)))
                    check_basin(doc)

    def test_cli_trace_and_tamper(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            out = Path(tmp, "basin.json")
            result = cli("basin", "examples/sorter.json", "--json", out, "--list")
            self.assertEqual(result.returncode, 0, result.stderr)
            doc = json.loads(out.read_text())
            self.assertEqual([s["class"] for s in doc["analysis"]["states"]],
                             ["escapable", "safe", "inevitable", "inevitable"])
            self.assertEqual(doc["analysis"]["deadlock_path"]["steps"], ["feed_jam", "trip_stop"])
            self.assertEqual(doc["analysis"]["avoid_lasso"]["cycle"]["steps"], ["recirculate"])
            self.assertEqual(cli("check-basin", out).returncode, 0)
            for mutate in [lambda r: r["edges"].pop(),
                           lambda r: r["analysis"]["avoid_lasso"]["cycle"].update(steps=[]),
                           lambda r: r["analysis"]["states"][2].update({"class":"safe"}),
                           lambda r: r["nodes"][0].update(deadlock=True),
                           lambda r: r.update(complete=False)]:
                bad = deepcopy(doc)
                mutate(bad)
                out.write_text(json.dumps(bad))
                self.assertEqual(cli("check-basin", out).returncode, 2)
            result = cli("basin", "examples/sorter.json", "--max-depth", 1, "--json", out)
            self.assertEqual(result.returncode, 0, result.stderr)
            partial = json.loads(out.read_text())
            self.assertEqual([s["class"] for s in partial["analysis"]["states"]],
                             ["unknown", "safe", "unknown"])
            self.assertEqual(cli("check-basin", out).returncode, 0)

    def test_escape_proof_survives_unrelated_cut_and_noninitial_selection(self):
        model = {"places": ["start", "halt", "spare"], "initial": {"start": 1},
                 "transitions": [{"id": "spin", "take": {"start": 1}, "put": {"start": 1}},
                                 {"id": "halt", "take": {"start": 1}, "put": {"halt": 1}},
                                 {"id": "divert", "take": {"start": 1}, "put": {"spare": 1}}]}
        net = Net.load(model)
        start = build_basin(net, max_states=2)
        self.assertFalse(start["complete"])
        self.assertEqual(start["analysis"]["states"][0],
                         {"class": "escapable", "can_deadlock": True,
                          "can_run_forever": True, "can_reach_cut": True})
        dead = build_basin(net, max_states=2, at=1)
        self.assertEqual(dead["analysis"]["deadlock_path"], {"steps": [], "markings": [[0, 1, 0]]})
        self.assertIsNone(dead["analysis"]["avoid_lasso"])
        check_basin(dead)

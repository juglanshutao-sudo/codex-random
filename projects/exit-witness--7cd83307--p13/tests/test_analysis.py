import itertools
import json
import subprocess
import sys
import unittest
from unittest.mock import patch
from pathlib import Path

from exit_witness import Analysis, all_paths_hit

ROOT = Path(__file__).resolve().parents[1]


def traces(graph, path):
    last = path[-1]
    if not graph[last] or last in path[:-1]:
        yield path
        return
    for child in graph[last]:
        yield from traces(graph, path + [child])


class OracleTests(unittest.TestCase):
    def test_every_three_node_graph(self):
        nodes = "abc"
        edges = list(itertools.product(nodes, repeat=2))
        for mask in range(1 << len(edges)):
            graph = {n: [] for n in nodes}
            for i, (a, b) in enumerate(edges):
                if mask & (1 << i):
                    graph[a].append(b)
            report = Analysis("a", graph)
            result = report.report()
            paths = {n: list(traces(graph, [n])) for n in graph}
            reached = set.union(*(set(p) for p in paths["a"]))
            self.assertEqual(set(result["termination"]), reached, mask)
            sensitive = {}
            for start in reached:
                exits = [p for p in paths[start] if not graph[p[-1]]]
                loops = [p for p in paths[start] if graph[p[-1]]]
                state = ("may_exit_or_diverge" if exits and loops else
                         "always_exits" if exits else "never_exits")
                self.assertEqual(result["termination"][start], state, mask)
                sensitive[start] = set.intersection(*(set(p) for p in paths[start]))
                self.assertEqual(set(result["maximal_postdominators"][start]), sensitive[start], mask)
                if exits:
                    common = set.intersection(*(set(p) for p in exits))
                    self.assertEqual(set(result["exit_postdominators"][start]), common, mask)
                    # The first mandatory successor along any simple ending path is the parent.
                    parent = next((n for n in exits[0][1:] if n in common), None)
                    self.assertEqual(result["exit_forest_parent"][start], parent, mask)
                else:
                    self.assertNotIn(start, result["exit_forest_parent"], mask)
            expected = set()
            for a, t in itertools.product(reached, repeat=2):
                outcomes = {t in sensitive[c] for c in graph[a]}
                if outcomes == {True, False}:
                    expected.add((a, t))
                e = report.explain(a, t)
                self.assertEqual(e["dependent"], outcomes == {True, False}, (mask, a, t))
                for case in e["successors"]:
                    c, w = case["successor"], case["witness"]
                    self.assertEqual(case["forces_target"], t in sensitive[c], mask)
                    if w["kind"] == "hit":
                        path = w["path"]
                        self.assertEqual(path[-1], t)
                        self.assertEqual(len(path) - 1, w["worst_case_edges"])
                        self.assertEqual(w["worst_case_edges"], max(p.index(t) for p in paths[c]))
                    elif w["kind"] == "exit":
                        path = w["path"]
                        self.assertFalse(graph[path[-1]])
                        self.assertNotIn(t, path)
                    else:
                        path = w["stem"] + w["cycle"]
                        self.assertEqual(w["cycle"][0], w["cycle"][-1])
                        self.assertGreaterEqual(len(w["cycle"]), 2)
                        self.assertNotIn(t, path)
                    self.assertEqual(path[0], c)
                    self.assertTrue(all(y in graph[x] for x, y in zip(path, path[1:])))
            seen = {(row["controller"], row["target"]) for row in result["control_dependence"]}
            self.assertEqual(seen, expected, mask)


class CliTests(unittest.TestCase):
    def cli(self, *args, raw=None):
        return subprocess.run([sys.executable, str(ROOT / "exit_witness.py"), *args],
                              input=raw, text=True, capture_output=True, cwd=ROOT)

    def test_only_requested_target_computed(self):
        data = json.loads((ROOT / "examples" / "split-length.json").read_text())
        with patch("exit_witness.all_paths_hit", wraps=all_paths_hit) as compute:
            result = Analysis(data["entry"], data["blocks"]).explain("c", "t")
        self.assertEqual(compute.call_count, 1)
        self.assertEqual(compute.call_args.args[-1], ["t"])
        hit = next(row["witness"] for row in result["successors"] if row["forces_target"])
        self.assertEqual(hit, {"kind": "hit", "path": ["s", "first", "second", "t"],
                               "worst_case_edges": 3})

    def test_examples_roundtrip(self):
        for args, expected in [(["report", "examples/cleanup.json"], "report.json"),
                               (["explain", "examples/cleanup.json", "dispatch", "cleanup"], "why-cleanup.json")]:
            run = self.cli(*args)
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertEqual(json.loads(run.stdout), json.loads((ROOT / "evidence" / expected).read_text()))

    def test_reject_invalid(self):
        for text in ['{}', '{"entry":"a","entry":"b","blocks":{}}',
                     '{"entry":"a","blocks":{"a":["z"]}}',
                     '{"entry":"a","blocks":{"a":["a","a"]}}', 'invalid']:
            run = self.cli("report", "-", raw=text)
            self.assertEqual((run.returncode, run.stdout), (2, ""))
        run = self.cli("explain", "examples/cleanup.json", "dispatch", "unused")
        self.assertEqual((run.returncode, run.stdout), (2, ""))

    def test_unconditional_cycle_and_user_named_exit(self):
        data = {"entry": "EXIT", "blocks": {"EXIT": ["β"], "β": ["EXIT"]}}
        run = self.cli("report", "-", raw=json.dumps(data))
        out = json.loads(run.stdout)
        self.assertEqual(out["exit_forest_parent"], {})
        self.assertEqual(out["maximal_postdominators"]["EXIT"], ["EXIT", "β"])
        self.assertEqual(out["control_dependence"], [])


if __name__ == "__main__":
    unittest.main()

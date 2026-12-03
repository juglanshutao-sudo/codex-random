import itertools
import json
from pathlib import Path
import subprocess
import sys
import unittest

from ribbon import GraphError, Ribbon, load

base = Path(__file__).resolve().parent


def sample(name):
    return load((base / "examples" / (name + ".json")).read_text())


def boundary_oracle(graph):
    """Glue corner endpoints on disc arcs and rectangle sides; count connected sets."""
    parent = {}
    def find(p):
        parent.setdefault(p, p)
        while parent[p] != p:
            p = parent[p]
        return p
    def attach(p, q):
        parent[find(p)] = find(q)
    for ring in graph.vertices.values():
        for i, dart in enumerate(ring):
            attach((dart, "right"), (ring[(i+1) % len(ring)], "left"))
    for a, b in graph.edges.values():
        attach((a, "left"), (b, "right"))
        attach((a, "right"), (b, "left"))
    groups = {}
    for (dart, side) in parent:
        if side == "left":
            groups.setdefault(find((dart, side)), set()).add(dart)
    return {frozenset(group) for group in groups.values()}


def all_three_edges():
    darts = list("abcdef")
    edges = {"red": ["a", "b"], "blue": ["c", "d"], "green": ["e", "f"]}
    for perm in itertools.permutations(darts):
        nxt = dict(zip(darts, perm))
        rings = {"isolated": []}
        while nxt:
            start = next(iter(nxt))
            cycle = []
            d = start
            while d in nxt:
                cycle.append(d)
                d = nxt.pop(d)
            rings[start] = cycle
        yield Ribbon({"vertices": rings, "edges": edges})


def signature(g):
    return g.sigma, g.edges, sum(not ring for ring in g.vertices.values())


class Examples(unittest.TestCase):
    def test_external_doctests(self):
        # SageMath R1.contract_edge(1); exact survivor rotation up to cyclic shift.
        g, _ = sample("sage-theta").edit("contract", "two")
        self.assertEqual(list(g.vertices.values()), [["1", "6", "2", "5"]])
        self.assertEqual((g.analyze()["total"]["genus_sum"], len(g.faces())), (1, 1))
        # surface-dynamics FatGraph vp02.contract_edge(4)
        g, _ = sample("surface-dynamics").edit("contract", "4")
        self.assertEqual(list(g.vertices.values()), [["0", "2", "1", "3"]])

    def test_two_bouquets(self):
        for key, fg in [("interlaced", (1, 1)), ("unlinked", (3, 0))]:
            t = sample(key).analyze()["total"]
            self.assertEqual((t["F"], t["genus_sum"]), fg)

    def test_domains(self):
        empty = Ribbon({"vertices": {}, "edges": {}})
        self.assertEqual(list(empty.analyze()["total"].values()), [0]*7)
        g = sample("disjoint")
        for op, c, f in [("delete", 4, 4), ("contract", 3, 3)]:
            result, _ = g.edit(op, "bridge")
            t = result.analyze()["total"]
            self.assertEqual((t["C"], t["F"], t["genus_sum"]), (c, f, 1))
        g = Ribbon({"vertices":{"v":["x","X"],"v/split":[]}, "edges":{"loop":["x","X"]}})
        result, w = g.edit("contract", "loop")
        self.assertEqual(result.vertices, {"v":[], "v/split":[], "v/split#":[]})
        self.assertEqual(w["removed_darts"], ["x","X"])
        g = Ribbon({"vertices":{"face/a":[],"v":["a","b"]}, "edges":{"loop":["a","b"]}})
        self.assertTrue(g.double_dual()[1]["bijective_vertices"])

    def test_bad_data(self):
        for case in [
            '{"vertices":{},"edges":{},"edges":{}}',
            '{"vertices":{"v":["a"]},"edges":{"e":["a","a"]}}',
            '{"vertices":{"v":["a","a"]},"edges":{}}',
            '{"vertices":{"v":["a"]},"edges":{}}',
            '{"vertices":{"v":["a",1]},"edges":{}}',
            '{"vertices":{"v":["a","b","c"]},"edges":{"a":["a","b"],"b":["b","c"]}}',
        ]:
            with self.subTest(case=case), self.assertRaises(GraphError):
                load(case)
        with self.assertRaisesRegex(GraphError, "absent from vertices"):
            sample("broken")

    def test_cli(self):
        cli = [sys.executable, "-B", str(base / "ribbon.py")]
        proc = subprocess.run(cli + ["dual", str(base/"examples/disjoint.json"), "--graph-only"],
                              capture_output=True, text=True, check=True)
        report = subprocess.run(cli + ["inspect","-"], input=proc.stdout, text=True,
                                capture_output=True, check=True)
        self.assertEqual(json.loads(report.stdout)["total"]["F"], 4)
        bad = subprocess.run(cli + ["contract", str(base/"examples/unlinked.json"), "oops"],
                             text=True, capture_output=True)
        self.assertEqual((bad.returncode, bad.stdout), (2, ""))
        self.assertIn("available edges", bad.stderr)


class Enumeration(unittest.TestCase):
    def test_all_labeled_rotations(self):
        count = 0
        for graph in all_three_edges():
            count += 1
            total = graph.analyze()["total"]
            faces = {frozenset(row["darts"]) for row in graph.faces() if row["darts"]}
            self.assertEqual(faces, boundary_oracle(graph))
            self.assertEqual(total["chi_capped"], 2 * total["C"] - 2 * total["genus_sum"])
            dual, _ = graph.dual()
            self.assertEqual(dual.analyze()["total"]["V"], total["F"])
            self.assertEqual(dual.analyze()["total"]["F"], total["V"])
            twice, witness = graph.double_dual()
            self.assertEqual(signature(twice), signature(graph))
            self.assertTrue(witness["bijective_vertices"])
            for edge, (a, b) in graph.edges.items():
                contracted, _ = graph.edit("contract", edge)
                deleted_dual, _ = dual.edit("delete", edge)
                self.assertEqual(signature(contracted), signature(deleted_dual.dual()[0]))
                if graph.owner[a] != graph.owner[b]:
                    result = contracted.analyze()["total"]
                    for k in ("C", "F", "genus_sum"):
                        self.assertEqual(total[k], result[k])
        self.assertEqual(count, 720)


if __name__ == "__main__":
    unittest.main(verbosity=2)

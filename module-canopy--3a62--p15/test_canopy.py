"""Executable checks. Run with python3 -B -m unittest -v."""
import copy
import itertools
import json
from pathlib import Path
import subprocess
import sys
import unittest

from canopy import FORMAT, Graph, InputError, expand, verify
from evidence.oracle import family

ROOT = Path(__file__).parent


def example(name):
    return json.loads((ROOT / "examples" / (name + ".json")).read_text(encoding="utf-8"))


def graph_data(n, pairs):
    return {"vertices": [str(i) for i in range(n)],
            "edges": [[str(i), str(j)] for i, j in pairs]}


def structural_types(root):
    result = {}

    def visit(node):
        if "vertex" in node:
            group = frozenset([node["vertex"]])
            result[group] = "leaf"
        else:
            group = frozenset().union(*(visit(c) for c in node["children"]))
            result[group] = node["kind"]
        return group

    if root is not None:
        visit(root)
    return result


def exhaustive_row(n, code):
    pairs = list(itertools.combinations(range(n), 2))
    data = graph_data(n, [p for i, p in enumerate(pairs) if code & (1 << i)])
    graph = Graph(data)
    cert = graph.decompose()
    assert cert == graph.decompose("exact"), (n, code, "solver disagreement")
    modules, strong = family(data)
    assert set(structural_types(cert["root"])) == strong, (n, code, "strong")
    assert expand(cert) == data, (n, code, "expand")
    edges = set(map(frozenset, data["edges"]))
    all_labels = set(data["vertices"])
    weak = len(modules - strong)
    for k in range(1, n + 1):
        for members in itertools.combinations(data["vertices"], k):
            group = frozenset(members)
            result = graph.query(members)
            outside = all_labels - group
            if group not in modules:
                x, y, z = (result[s] for s in ("splitter", "adjacent", "nonadjacent"))
                assert result["status"] == "nonmodule" and x in outside and {y, z} <= group
                assert frozenset((x, y)) in edges and frozenset((x, z)) not in edges
            else:
                adjacent = {x for x in outside if all(frozenset((x, y)) in edges for y in group)}
                assert set(result["outside_all"]) == adjacent
                assert set(result["outside_none"]) == outside - adjacent
                if group in strong:
                    assert result["status"] == "strong"
                else:
                    h = frozenset(result["overlapping_module"])
                    assert result["status"] == "weak" and h in modules
                    assert h & group and h - group and group - h
    return (n, code, len(data["edges"]), len(strong), weak, (1 << n) - 1 - len(modules))


def stress_fixtures():
    n = 16
    pairs = list(itertools.combinations(range(n), 2))
    for name, selected, root, strong in [
        ("clique", pairs, "series", 17),
        ("independent", [], "parallel", 17),
        ("path", [(i, i+1) for i in range(n-1)], "prime", 17),
        ("complete-bipartite", [(i, j) for i, j in pairs if i < 8 <= j], "series", 19),
        ("alternating-threshold", [(i, j) for i, j in pairs if j % 2], "series", 31),
    ]:
        yield name, graph_data(n, selected), root, strong


class CanopyTests(unittest.TestCase):
    def test_exhaustive_through_order_five(self):
        for n in range(6):
            for code in range(1 << (n * (n - 1) // 2)):
                with self.subTest(n=n, code=code):
                    exhaustive_row(n, code)

    def test_bound_and_symmetry(self):
        for name, data, kind, count in stress_fixtures():
            with self.subTest(name=name):
                graph = Graph(data)
                cert = graph.decompose()
                self.assertEqual(cert["root"]["kind"], kind)
                self.assertEqual(len(structural_types(cert["root"])), count)
                self.assertTrue(verify(graph, cert)["matches"])
                groups = set(structural_types(cert["root"]))
                if name == "complete-bipartite":
                    self.assertIn(frozenset(map(str,range(8))), groups)
                    self.assertIn(frozenset(map(str,range(8,16))), groups)
                if name == "alternating-threshold":
                    for k in range(2,17):
                        self.assertIn(frozenset(map(str,range(k))), groups)

    def test_relabel_and_complement(self):
        data = example("courtyard")
        original = Graph(data).decompose()
        expected = structural_types(original["root"])
        labels = data["vertices"]
        occupied = set(map(frozenset, data["edges"]))
        comp = {"vertices": labels, "edges": [list(p) for p in itertools.combinations(labels, 2)
                                                if frozenset(p) not in occupied]}
        dual = {"series": "parallel", "parallel": "series", "prime": "prime", "leaf": "leaf"}
        self.assertEqual(structural_types(Graph(comp).decompose()["root"]),
                         {g: dual[k] for g, k in expected.items()})
        ren = dict(zip(labels, ["-2", "10", "A/B", "雪", "3", " a", "2", "A\nZ"]))
        new = {"vertices": [ren[v] for v in reversed(labels)],
               "edges": [[ren[b], ren[a]] for a, b in reversed(data["edges"])]}
        graph = Graph(new)
        cert = graph.decompose()
        self.assertEqual(structural_types(cert["root"]),
                         {frozenset(ren[v] for v in g): k for g, k in expected.items()})
        self.assertTrue(verify(graph, cert)["matches"])

    def test_reference_examples(self):
        # Sage octahedron example: complete tripartite graph with three 2-vertex parts.
        bags = [set("23"), set("14"), set("05")]
        data = graph_data(6, [(a, b) for a, b in itertools.combinations(range(6), 2)
                              if not any({str(a), str(b)} <= bag for bag in bags)])
        types = structural_types(Graph(data).decompose()["root"])
        self.assertEqual(types[frozenset("012345")], "series")
        self.assertEqual({g for g,k in types.items() if k == "parallel"}, set(map(frozenset,bags)))
        # Spinner's README example: path on four vertices, prime root.
        self.assertEqual(Graph(graph_data(4, [(0, 1), (1, 2), (2, 3)])).decompose()["root"]["kind"], "prime")

    def test_kind_only_baseline(self):
        path = [(0, 1), (1, 2), (2, 3), (3, 4)]
        p = Graph(graph_data(5, path))
        c = Graph(graph_data(5, path + [(0, 4)]))
        pc, cc = p.decompose(), c.decompose()
        self.assertEqual(structural_types(pc["root"]), structural_types(cc["root"]))
        self.assertEqual(pc["root"]["children"], cc["root"]["children"])
        self.assertEqual(verify(c, pc), {"matches": False, "edge": ["0", "4"],
                                         "in_graph": True, "in_expansion": False})

    def test_bad_input_and_empty(self):
        for data in [example("bad-duplicate"), {"vertices": ["a"], "edges": [["a", "a"]]},
                     {"vertices": ["a"], "edges": [["a", "z"]]}, graph_data(129, []),
                     {"vertices": [False], "edges": []}, {"vertices": ["a", "a"], "edges": []}]:
            with self.assertRaises(InputError):
                Graph(data)
        for n in (0, 1, 2):
            data = graph_data(n, [])
            self.assertEqual(expand(Graph(data).decompose()), data)
        graph = Graph(example("label-pair"))
        for group in ([], ["2","2"], ["missing"]):
            with self.assertRaises(InputError):
                graph.query(group)

    def test_bad_certificates(self):
        cert = Graph(example("courtyard")).decompose()
        for change in ("prime", "duplicate", "leaf", "missing", "nested", "bool", "type"):
            test = copy.deepcopy(cert)
            root = test["root"]
            if change == "prime":
                root["edges"] = [[0,1],[1,2],[2,3]]  # 5th child isolated; first 4 form a module.
            elif change == "duplicate":
                root["edges"].append(list(reversed(root["edges"][0])))
            elif change == "leaf":
                root["children"][-1] = root["children"][-2]
            elif change == "missing":
                test["vertices"].append("extra")
            elif change == "nested":
                leaves = root["children"][0]["children"]
                root["children"][0]["children"] = [
                    {"kind": "series", "edges":[[0,1]], "children": leaves[:2]}, leaves[2]]
                root["children"][0]["edges"] = [[0,1]]
            elif change == "bool":
                root["edges"][0] = [False,1]
            else:
                root["kind"] = "parallel"
            with self.subTest(change=change), self.assertRaises(InputError):
                expand(test)

    def test_cli_errors_and_exit_codes(self):
        cmd = [sys.executable, "-B", str(ROOT / "canopy.py")]
        def run(args, stdin=None):
            return subprocess.run(cmd + args, input=stdin, text=True, capture_output=True, cwd=ROOT)
        result = run(["decompose", "examples/label-pair.json"])
        self.assertEqual(result.returncode, 0)
        self.assertEqual(json.loads(result.stdout)["format"], FORMAT)
        graph = Graph(graph_data(2, []))
        mismatch = run(["verify", "examples/label-pair.json", "-"], json.dumps(graph.decompose()))
        self.assertEqual(mismatch.returncode, 1)
        bad = run(["decompose", "-"], '{"vertices":[],"vertices":[],"edges":[]}')
        self.assertEqual(bad.returncode, 2)
        self.assertIn("duplicate JSON field", bad.stderr)
        self.assertEqual(bad.stdout, "")
        self.assertEqual(run(["query", "examples/label-pair.json", "--", "2"]).returncode, 0)


if __name__ == "__main__":
    unittest.main()

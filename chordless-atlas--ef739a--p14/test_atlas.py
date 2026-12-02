import copy
import json
import subprocess
import sys
import unittest
from itertools import combinations, permutations
from pathlib import Path

from atlas import mcs, solve
from graphio import graph
from verify import check_peo, verify

BASE = Path(__file__).resolve().parent


def example(name):
    return graph(json.loads((BASE / "examples" / (name + ".json")).read_text()))


def has_cycle(masks, subsets):
    """Independent oracle: look for a connected, induced 2-regular subset."""
    for subset, nodes in subsets:
        if all((masks[v] & subset).bit_count() == 2 for v in nodes):
            reach = 1 << nodes[0]
            while True:
                expanded = reach
                for v in nodes:
                    if (1 << v) & reach:
                        expanded |= masks[v] & subset
                if reach == expanded:
                    break
                reach = expanded
            if reach == subset:
                return True
    return False


class TestCertificates(unittest.TestCase):
    def test_exhaustive(self):
        counts = []
        for n in range(7):
            labels = [str(i) for i in range(n)]
            pairs = list(combinations(range(n), 2))
            subsets = [(sum(1 << i for i in nodes), nodes) for size in range(4, n+1)
                       for nodes in combinations(range(n), size)]
            nonchordal = 0
            for mask in range(1 << len(pairs)):
                adj, masks = {v: set() for v in labels}, [0]*n
                for j, (a, b) in enumerate(pairs):
                    if mask & (1 << j):
                        adj[labels[a]].add(labels[b])
                        adj[labels[b]].add(labels[a])
                        masks[a] |= 1 << b
                        masks[b] |= 1 << a
                proof = solve(adj)
                has_hole = has_cycle(masks, subsets)
                self.assertEqual(proof["chordal"], not has_hole, (n, mask))
                self.assertEqual(bool(verify(adj, proof)), has_hole)
                nonchordal += has_hole
            counts.append((len(pairs), nonchordal))
        print("Exhaustive (graphs, nonchordal):", [(1 << e, c) for e, c in counts])
        self.assertEqual(counts[-2][1], 202)

    def test_tampering(self):
        adj = example("reading-room")
        proof = solve(adj)
        self.assertEqual(verify(adj, proof), 1)
        self.assertCountEqual([x["kind"] for x in proof["components"]], ["hole", "peo", "peo"])
        def replace(entry, vertices):
            copy_ = copy.deepcopy(proof)
            copy_["components"][entry]["vertices"] = vertices
            return copy_

        invalid = [dict(proof, chordal=True), dict(proof, components=proof["components"][:-1]),
                   dict(proof, components=[proof["components"][0]]*3),
                   replace(0, ["A","B","C","hub"]), replace(0, ["A","B","C"]),
                   replace(0, ["A","B","D","E"]), replace(1, ["L","K","M","N"]),
                   replace(1, ["L","K","M"]), replace(2, ["K"]), replace(0, ["A","B","A","E"])]
        for bad in invalid:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                verify(adj, bad)

    def test_mcs_each_choice(self):
        adj = example("petersen")
        seen = set()
        for v, weight in mcs(adj, set(adj)):
            unnumbered = set(adj) - seen
            self.assertEqual(v, min(unnumbered, key=lambda x: (-len(adj[x] & seen), x)))
            self.assertEqual(weight, len(adj[v] & seen))
            seen.add(v)

    def test_all_four_vertex_orderings(self):
        names = list("abcd")
        edges = list(combinations(names, 2))
        for mask in range(1 << len(edges)):
            adj = graph({"vertices": names, "edges": [list(e) for i, e in enumerate(edges) if mask >> i & 1]})
            for order in permutations(names):
                ok = all(b in adj[a] for i, v in enumerate(order)
                         for a, b in combinations(adj[v] & set(order[i+1:]), 2))
                if ok:
                    check_peo(adj, order)
                else:
                    with self.assertRaises(ValueError):
                        check_peo(adj, order)

    def test_dense_and_sparse_ties(self):
        vertices = [f"v{i}" for i in range(60)]
        for edges in (list(combinations(vertices, 2)), list(zip(vertices, vertices[1:]))):
            adj = graph({"vertices": vertices, "edges": [list(e) for e in edges]})
            trace = mcs(adj, set(adj))
            selected = set()
            for v, score in trace:
                available = set(vertices) - selected
                self.assertEqual(v, min(available, key=lambda x: (-len(adj[x] & selected), x)))
                self.assertEqual(score, len(adj[v] & selected))
                selected.add(v)
            self.assertEqual(len(selected), len(vertices))

    def test_summary(self):
        run = subprocess.run([sys.executable, "-B", BASE/"atlas.py", "summary",
                              BASE/"examples"/"reading-room.json"], capture_output=True, text=True, check=True)
        self.assertIn("Maximum clique size 3", run.stdout)
        self.assertIn("Maximum clique size 1", run.stdout)
        self.assertIn("Induced cycle of length 5", run.stdout)
        self.assertIn("(1 more)", run.stdout)
        self.assertEqual(run.stdout.count("Component "), 3)

    def test_flexible_certificate(self):
        adj = graph({"vertices":["a","b","c","d","e"],"edges":[["a","b"],["b","c"],["c","d"],["d","a"]]})
        proof = solve(adj)
        proof["components"].reverse()
        proof["components"][1]["vertices"] = ["d","c","b","a"]
        self.assertEqual(verify(adj, proof), 1)

    def test_input_and_cli(self):
        for data in ('{"vertices":["a"],"edges":[["a","a"]]}',
                     '{"vertices":[],"vertices":[],"edges":[]}', '[]',
                     '{"vertices":["a","b"],"edges":[["a","b"],["b","a"]]}',
                     '{"vertices":["a"],"edges":[["a",[]]]}'):
            proc = subprocess.run([sys.executable, "-B", BASE/"atlas.py", "solve", "-"],
                                  input=data, text=True, capture_output=True)
            self.assertEqual(proc.returncode, 2)
            self.assertFalse(proc.stdout)
            self.assertNotIn("Traceback", proc.stderr)
        for filename in sorted((BASE/"examples").glob("*.json")):
            if filename.name.endswith(".proof.json"):
                continue
            solve_run = subprocess.run([sys.executable,"-B",BASE/"atlas.py","solve",filename],
                                       capture_output=True,check=True)
            subprocess.run([sys.executable,"-B",BASE/"verify.py",filename,"-"], input=solve_run.stdout,
                           capture_output=True, check=True)


if __name__ == "__main__":
    unittest.main()

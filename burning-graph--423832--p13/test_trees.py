"""Enumerate oriented choices of individual nonloop edges as an independent oracle."""
from itertools import product
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from burning import Graph
from test_burning import BRIDGE, ROOT, analyze


class BijectionTests(unittest.TestCase):
    def test_bijection_onto_all_rooted_edge_choices(self):
        cases = [BRIDGE, dict(vertices=["q","t","s","r"],sink="s",edges=[
            ["r","r",1],["t","r",2],["q","r",1],["t","s",2],["s","q",1],["q","t",1]],
            chips={"q":0,"t":0,"r":0}),
            dict(vertices=["s"],sink="s",edges=[],chips={})]
        for doc in cases:
            graph = Graph(doc)
            parents = {v: [] for v in graph.sites}
            for v, w, count in doc["edges"]:
                if v == w:
                    continue
                for a,b in ((v,w),(w,v)):
                    if a in parents:
                        parents[a].extend((b,i) for i in range(1,count+1))
            valid = set()
            for choices in product(*parents.values()):
                links = dict(zip(parents, choices))
                for start in links:
                    seen = set()
                    v = start
                    while v in links and v not in seen:
                        seen.add(v)
                        v = links[v][0]
                    if v != graph.sink:
                        break
                else:
                    valid.add(choices)
            observed = set()
            for hs in product(*(range(graph.degree[v]) for v in graph.sites)):
                heights = dict(zip(graph.sites, hs))
                burn = graph.burn(heights)
                if burn["recurrent"]:
                    tree = graph.to_tree(heights, burn["layers"])
                    signature = tuple(tuple(tree[v]) for v in graph.sites)
                    self.assertNotIn(signature, observed)
                    observed.add(signature)
                    self.assertEqual(graph.from_tree(tree), heights)
            self.assertEqual(observed, valid)
            self.assertEqual(len(valid), graph.count(0)["determinant"])

    def test_large_multiplicity_tree_lookup(self):
        n = 10**70
        graph = Graph(dict(vertices=["s","a"],sink="s",edges=[["a","s",n]],chips={"a":0}))
        tree = graph.to_tree({"a":0}, [["s"],["a"]])
        self.assertEqual(tree, {"a":["s",n]})
        self.assertEqual(graph.from_tree(tree),{"a":0})

    def test_malformed_certificates(self):
        g = Graph(BRIDGE)
        errors = [{"a":["b",1],"b":["a",1]}, {"b":["a",1]}, {"a":["s",2],"b":["s",1]},
                  {"a":["b",True],"b":["s",1]}, {"a":["a",1],"b":["s",1]}]
        for tree in errors:
            with self.subTest(tree=tree), self.assertRaises(ValueError):
                g.from_tree(tree)

    def test_cli_round_trip(self):
        r = analyze(BRIDGE,"--tree")
        self.assertEqual(r["tree"],{"a":["b",1], "b":["s",2]})
        with tempfile.TemporaryDirectory() as folder:
            tree = Path(folder) / "tree.json"
            tree.write_text(json.dumps(r["tree"]))
            cmd = [sys.executable,"-B",str(ROOT/"burning.py"),str(ROOT/"examples"/"bridge.json"),
                   "--decode-tree",str(tree)]
            run = subprocess.run(cmd,capture_output=True,text=True,check=True)
            self.assertEqual(json.loads(run.stdout)["configuration"],r["stable"])

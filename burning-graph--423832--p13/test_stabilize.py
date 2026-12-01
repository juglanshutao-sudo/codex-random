import json
from pathlib import Path
import random
import subprocess
import sys
import unittest

from burning import Graph
from test_burning import ROOT


class AlternatingFirings(unittest.TestCase):
    def test_dissipative_bottleneck(self):
        m = 10**24
        data = dict(vertices=["a","b","s"], sink="s", edges=[["a","b",m],["b","s",1]],
                    chips={"a":2*m+1,"b":0})
        run = subprocess.run([sys.executable, "-B", str(ROOT / "burning.py"), "-"],
                             input=json.dumps(data), text=True, capture_output=True,
                             timeout=3, check=True)
        out = json.loads(run.stdout)
        self.assertEqual(out["stable"], {"a":1,"b":m})
        self.assertEqual(out["odometer"], {"a":m+2,"b":m})
        self.assertEqual(out["sink_flux"], m)

    def test_pair_shortcuts_vs_elementary_toppling_with_external_edges_and_loops(self):
        rng = random.Random(413)
        labels = ["a","b","c","s"]
        for _ in range(120):
            edges = [["a","b",rng.randint(2,15)], ["b","c",rng.randint(1,3)], ["c","s",1]]
            for i,v in enumerate(labels):
                for w in labels[i:]:
                    count = rng.randrange(4)
                    if count:
                        edges.append([v,w,count])
            sites = labels[:-1]
            chips = {v:rng.randint(0,50) for v in sites}
            graph = Graph(dict(vertices=labels,sink="s",edges=edges,chips=chips))
            heights = dict(chips)
            # Reverse order, one physical firing at a time, expanded endpoints.
            physical = {v:[] for v in sites}
            for v,w,m in edges:
                if v in physical: physical[v].extend([w]*m)
                if w in physical: physical[w].extend([v]*m)
            fires = dict.fromkeys(sites,0)
            flux = 0
            while True:
                v = next((v for v in reversed(sites) if heights[v]>=len(physical[v])),None)
                if v is None:
                    break
                heights[v] -= len(physical[v])
                fires[v] += 1
                for w in physical[v]:
                    if w == "s": flux += 1
                    else: heights[w] += 1
            self.assertEqual(graph.stabilize(),(heights,fires,flux))

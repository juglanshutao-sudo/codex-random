"""Independent assignment oracle over explicit vertices of labelled quartets."""
from itertools import product
import json
from pathlib import Path
import subprocess
import sys
import unittest

import bough
from test_bough import example, read

HERE = Path(__file__).resolve().parent


def signature(states):
    return tuple(sorted(states.items()))


class Reconstruction(unittest.TestCase):
    def verify_oracle(self, result):
        # Literal product over every internal state and allowed tip completion.
        # No tree traversal, subtree optimization or Fitch operations.
        domain = result["alphabet"] or [None]
        options = {}
        for node in result["nodes"]:
            cell = node.get("observation", "?")
            options[node["id"]] = domain if cell == "?" else cell.split("|")
        edges = [tuple(edge["nodes"]) for edge in result["edges"]]
        best = float("inf")
        optimum = {}
        for vals in product(*options.values()):
            states = dict(zip(options, vals))
            changes = {edge for edge in edges if states[edge[0]] != states[edge[1]]}
            value = len(changes)
            if value < best:
                best, optimum = value, {}
            if value == best:
                optimum[signature(states)] = changes
        self.assertEqual(result["score"], best)
        self.assertEqual(result["pattern_count"], len(optimum))
        self.assertEqual(result["assignment_count"], len(optimum) if result["alphabet"] else None)
        for node in result["nodes"]:
            self.assertEqual(set(node["possible_states"]), {dict(m)[node["id"]] for m in optimum})
        for edge in result["edges"]:
            self.assertEqual(edge["changed_classes"],
                             sum(tuple(edge["nodes"]) in changes for changes in optimum.values()))
        observed = set()
        for model in result["examples"]:
            key = signature(model["states"])
            self.assertIn(key, optimum)
            self.assertNotIn(key, observed)
            observed.add(key)
            self.assertEqual({tuple(pair) for pair in model["changes"]}, optimum[key])
            self.assertEqual(len(model["changes"]), best)
        return observed, set(optimum)

    def test_all_quartets_binary_uncertainty_including_every_model(self):
        names = ("A", "B", "C", "D")
        trees = bough.ordered_trees(names)
        # Check the generated graph against the three hand-listed quartet splits.
        for tree, mate in zip(trees, [1, 2, 3]):
            adjacent_to = {}
            for u, v in tree.edges:
                if u >= 0:
                    adjacent_to[u] = v
                if v >= 0:
                    adjacent_to[v] = u
            self.assertEqual(adjacent_to[0], adjacent_to[mate])
        for cells in product(("0", "1", "0|1", "?"), repeat=4):
            mat = read("site,A,B,C,D\nx," + ",".join(cells))
            for i, tree in enumerate(trees):
                r = bough.reconstruct(tree, names, mat.sites[0], f"T{i+1:03}", limit=1000)
                shown, all_models = self.verify_oracle(r)
                self.assertEqual(shown, all_models)
                self.assertEqual(r["score"], bough.site_cost(tree, mat.sites[0].masks))

    def test_five_leaves_all_cases(self):
        mat = example("river-ferry.csv")
        for i, tree in enumerate(bough.ordered_trees(mat.names)):
            for site in mat.sites:
                r = bough.reconstruct(tree, mat.names, site, f"T{i+1:03}", limit=1)
                self.verify_oracle(r)
                self.assertEqual(len(r["examples"]), 1)
                self.assertEqual(r["score"], bough.site_cost(tree, site.masks))

    def test_cli_names_and_no_concrete_state_when_all_missing(self):
        cli = [sys.executable, "-B", str(HERE/"bough.py"), str(HERE/"examples"/"river-ferry.csv")]
        for args in (["--tree", "T003"], ["--tree","T000","--site","02 行人"],
                     ["--tree","T003","--site","行人"], ["--limit","0"],
                     ["--tree","T003","--site","02 行人","-f","newick"]):
            proc = subprocess.run(cli+args, capture_output=True)
            self.assertEqual((proc.returncode,proc.stdout), (2,b""))
        base = cli + ["--tree","T003","--site"]
        r = json.loads(subprocess.check_output(base+["07 残尾","-f","json"]))
        self.assertTrue(r["all_missing"])
        self.assertIsNone(r["assignment_count"])
        self.assertTrue(all(v is None for v in r["examples"][0]["states"].values()))
        r = json.loads(subprocess.check_output(base+["02 行人","--limit","1","-f","json"]))
        self.assertEqual((r["score"], r["assignment_count"], len(r["examples"])), (2, 2, 1))
        self.assertEqual(sum(edge["changed_classes"] for edge in r["edges"]), 4)


if __name__ == "__main__":
    unittest.main()

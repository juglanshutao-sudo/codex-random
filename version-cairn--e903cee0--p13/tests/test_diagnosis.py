import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import cairn

HERE = Path(__file__).resolve().parents[1]


def edge(n, allow="*"):
    return {"package": n, "allow": allow}


def ver(v, *edges):
    return {"label": v, "requires": list(edges)}


def chain():
    cat = {f"link{i}": [ver("v", edge(f"link{i+1}"))] for i in range(19)}
    cat["link19"] = [ver("v", edge("terminal", ["a"]))]
    cat["terminal"] = [ver("a"), ver("b")]
    roots = [edge("link0"), edge("terminal", ["b"])]
    return cat, roots


class Diagnosis(unittest.TestCase):
    def test_inductive_chain_proof_without_search(self):
        cat, roots = chain()
        proof = cairn.resolve(cat, roots)
        diagnosis = proof["diagnosis"]
        self.assertEqual(diagnosis["mode"], "forced")
        self.assertEqual(diagnosis["clash"]["package"], "terminal")
        self.assertEqual([s["package"] for s in diagnosis["steps"]], [f"link{i}" for i in range(20)])
        with patch.object(cairn, "search", side_effect=AssertionError("unexpected search")):
            self.assertTrue(cairn.verify(cat, roots, proof))

    def test_corrupt_derivation_does_not_certify_conflict(self):
        cat, roots = chain()
        proof = cairn.resolve(cat, roots)
        for path, value in [
            (("steps", 0, "label"), "unknown"),
            (("steps", 1, "via"), [{"step": 2, "edge": 0}]),
            (("steps", 1, "via"), [{"step": 0, "edge": 12}]),
            (("steps", 1, "via"), [{"root": False}]),
            (("clash", "package"), "link19"),
            (("clash", "via"), [{"root": 1}]),
            (("steps", 2, "via"), {"nonsense": True}),
        ]:
            broken = copy.deepcopy(proof)
            node = broken["diagnosis"]
            for key in path[:-1]:
                node = node[key]
            node[path[-1]] = value
            with self.subTest(path=path), self.assertRaises(ValueError):
                cairn.verify(cat, roots, broken)

    def test_branching_search_and_legacy_verification(self):
        cat = {"camera": [ver("a", edge("missing")), ver("b", edge("missing"))]}
        roots = [edge("camera")]
        proof = cairn.resolve(cat, roots)
        self.assertEqual(proof["diagnosis"], {"mode": "search"})
        self.assertTrue(cairn.verify(cat, roots, proof))
        del proof["diagnosis"]
        self.assertTrue(cairn.verify(cat, roots, proof))
        # A feasible alternate changes a one-root core into a false claim.
        cat["camera"][1]["requires"] = []
        proof.update(cairn.header(cat, roots))
        with self.assertRaises(ValueError):
            cairn.verify(cat, roots, proof)

    def test_three_way_clash_needs_all_three_roots(self):
        cat = {"profile": [ver(x) for x in ("a", "b", "c")]}
        roots = [edge("profile", ["a","b"]), edge("profile", ["b","c"]), edge("profile", ["a","c"])]
        proof = cairn.resolve(cat, roots)
        self.assertEqual(proof["core"], [0, 1, 2])
        self.assertEqual(proof["diagnosis"]["clash"]["via"], [{"root": 0}, {"root": 1}, {"root": 2}])
        self.assertEqual(proof["diagnosis"]["steps"], [])
        self.assertTrue(cairn.verify(cat, roots, proof))

    def test_outside_core_cannot_substitute_as_premise(self):
        cat = {"drive": [ver("a"), ver("b")]}
        roots = [edge("drive", ["a"]), edge("drive", ["a"]), edge("drive", ["b"])]
        proof = cairn.resolve(cat, roots)
        self.assertEqual(proof["core"], [1, 2])
        proof["diagnosis"]["clash"]["via"][0] = {"root": 0}
        with self.assertRaisesRegex(ValueError, "outside the root core"):
            cairn.verify(cat, roots, proof)

    def test_explain_cli(self):
        cat, roots = chain()
        with tempfile.TemporaryDirectory() as name:
            paths = [Path(name) / f for f in ("catalog", "roots", "conflict")]
            for p, obj in zip(paths, (cat, roots, cairn.resolve(cat, roots))):
                p.write_text(json.dumps(obj))
            ret = subprocess.run([sys.executable, HERE/"cairn.py", "explain", *paths], capture_output=True, text=True)
            self.assertEqual(ret.returncode, 0, ret.stderr)
            for word in ("terminal", "root[1]", "link19", "['b']", "['a']"):
                self.assertIn(word, ret.stdout)

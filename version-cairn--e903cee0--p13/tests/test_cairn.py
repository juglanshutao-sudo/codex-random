import itertools
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import cairn

HERE = Path(__file__).resolve().parents[1]


def req(package, allow="*"):
    return {"package": package, "allow": allow}


def release(label, *needs):
    return {"label": label, "requires": list(needs)}


CYCLE = {"bridge": [release("new", req("reader", ["v2"])), release("old", req("reader", ["v1"]))],
         "reader": [release("v2", req("bridge", ["old"])), release("v1", req("bridge", ["old"]))]}


def oracle(catalog, roots):
    """Enumerate even unreachable choices; prune unused names via graph reachability."""
    names = tuple(catalog)
    good = []
    domains = [[None] + [v["label"] for v in catalog[n]] for n in names]
    for labels in itertools.product(*domains):
        selection = dict(zip(names, labels))
        reached, todo = set(), list(roots)
        while todo:
            edge = todo.pop()
            n, accept = edge["package"], edge["allow"]
            value = selection.get(n)
            if value is None or (accept != "*" and value not in accept):
                break
            if n not in reached:
                reached.add(n)
                todo.extend(next(v["requires"] for v in catalog[n] if v["label"] == value))
        else:
            if reached == {n for n in names if selection[n] is not None}:
                good.append({n: selection[n] for n in reached})
    return good


class Resolution(unittest.TestCase):
    def test_older_candidate_closes_cycle(self):
        self.assertEqual(cairn.solve(CYCLE, [req("bridge")]), {"bridge": "old", "reader": "v1"})

    def test_core_and_each_single_deletion(self):
        catalog = {"deck": [release("r", req("codec", ["a"]))], "codec": [release("a"), release("b")]}
        roots = [req("codec"), req("deck"), req("codec", ["b"])]
        proof = cairn.resolve(catalog, roots)
        self.assertEqual(proof["core"], [1, 2])
        self.assertTrue(cairn.verify(catalog, roots, proof))
        proof["relaxations"][0]["selection"] = {}
        with self.assertRaises(ValueError):
            cairn.verify(catalog, roots, proof)

    def test_exact_lock_closure(self):
        catalog = dict(CYCLE, spare=[release("x")])
        roots = [req("bridge")]
        proof = cairn.resolve(catalog, roots)
        self.assertTrue(cairn.verify(catalog, roots, proof))
        for selection in ({}, {"bridge": "new", "reader": "v2"}, dict(proof["selection"], spare="x")):
            with self.assertRaises(ValueError):
                cairn.verify(catalog, roots, dict(proof, selection=selection))

    def test_absent_empty_and_duplicate_roots(self):
        for roots, indices in (([], None), ([req("absent")], [0]), ([req("bridge", []), req("bridge", [])], [1])):
            proof = cairn.resolve(CYCLE, roots)
            self.assertEqual(proof.get("core"), indices)
            self.assertTrue(cairn.verify(CYCLE, roots, proof))

    def test_exhaustive_two_node_oracle(self):
        options = [None, [], ["x"], ["y"], "*"]
        requests = [[], [req("a")], [req("a", ["x"]), req("b", ["y"])], [req("b", ["x"])],
                    [req("a"), req("b"), req("a", ["y"])]]
        for edges in itertools.product(options, repeat=4):
            cat = {}
            for idx, (n, other) in enumerate((("a", "b"), ("b", "a"))):
                cat[n] = []
                for j, label in enumerate(("x", "y")):
                    allow = edges[idx * 2 + j]
                    needs = [] if allow is None else [req(other, allow)]
                    cat[n].append(release(label, *needs))
            for roots in requests:
                valid = oracle(cat, roots)
                proof = cairn.resolve(cat, roots)
                if valid:
                    self.assertIn(proof.get("selection"), valid, (cat, roots))
                else:
                    core = [roots[i] for i in proof["core"]]
                    self.assertFalse(oracle(cat, core))
                    for i, repair in enumerate(proof["relaxations"]):
                        self.assertIn(repair["selection"], oracle(cat, core[:i] + core[i + 1:]))
                self.assertTrue(cairn.verify(cat, roots, proof))

    def test_deep_chain(self):
        cat = {str(i): [release("x", req(str(i+1)))] for i in range(1050)}
        cat["1050"] = [release("x")]
        self.assertEqual(len(cairn.solve(cat, [req("0")])), 1051)

    def test_cli_error_recovery(self):
        def cli(*args):
            return subprocess.run([sys.executable, HERE / "cairn.py", *args], capture_output=True, text=True)
        with tempfile.TemporaryDirectory() as tmp:
            cat, roots, out = [Path(tmp) / s for s in ("catalog.json", "roots.json", "result.json")]
            cat.write_text(json.dumps(CYCLE))
            roots.write_text(json.dumps([req("bridge", ["new"])]))
            self.assertEqual(cli("resolve", cat, roots, "-o", out).returncode, 1)
            self.assertEqual(cli("verify", cat, roots, out).returncode, 0)
            roots.write_text(json.dumps([req("bridge")]))
            self.assertEqual(cli("verify", cat, roots, out).returncode, 2)
            self.assertEqual(cli("resolve", cat, roots, "-o", out).returncode, 0)
            self.assertEqual(cli("verify", cat, roots, out).returncode, 0)
            saved = out.read_bytes()
            self.assertEqual(cli("resolve", cat, roots, "-o", cat).returncode, 2)
            roots.write_text('{"duplicate":1,"duplicate":2}')
            result = cli("resolve", cat, roots, "-o", out)
            self.assertEqual(result.returncode, 2)
            self.assertIn("duplicate", result.stderr)
            self.assertEqual(out.read_bytes(), saved)

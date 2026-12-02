import itertools
import json
from math import gcd
from pathlib import Path
import subprocess
import sys
import unittest

from passport import solve


ROOT = Path(__file__).resolve().parents[1]


def determinant(a, b):
    return a[0]*b[1] - a[1]*b[0]


def expected(gens, target):
    """Independent criteria using determinantal divisors and a primitive line."""
    index = gcd(*(determinant(a,b) for a,b in itertools.combinations(gens,2)))
    if index:
        return 2, index, all(determinant(g, target) % index == 0 for g in gens)
    nonzero = next((g for g in gens if any(g)), None)
    if nonzero is None:
        return 0, "infinite", not any(target)
    unit = gcd(*nonzero)
    px, py = (v // unit for v in nonzero)
    axis, step = (0, px) if px else (1, py)
    spacing = gcd(*(g[axis] // step for g in gens))
    on_line = determinant(nonzero, target) == 0
    return 1, "infinite", on_line and target[axis] % (spacing * step) == 0


def linear(weights, gens):
    return [sum(w * g[j] for w,g in zip(weights,gens)) for j in (0,1)]


class PassportTests(unittest.TestCase):
    def check(self, gens, targets):
        doc = solve({"generators": gens, "targets": targets})
        for basis_col, weights in zip(doc["basis"], doc["basis_coefficients"]):
            self.assertEqual(linear(weights, gens), basis_col)
        for t, rec in zip(targets, doc["results"]):
            self.assertEqual((doc["rank"], doc["index"], rec["member"]), expected(gens,t))
            if not rec["member"]:
                proof = rec["obstruction"]
                u, v = proof["normal"]
                m = proof["modulus"]
                residues = [u*x + v*y for x,y in [*gens, t]]
                if m:
                    residues = [r % m for r in residues]
                self.assertEqual(residues[:-1], [0]*len(gens))
                self.assertEqual(residues[-1], proof["target_value"])
                self.assertNotEqual(residues[-1], 0)
            self.assertEqual(len(rec["coefficients"]), len(gens))
            p = linear(rec["coefficients"], gens)
            self.assertEqual(p, linear(rec["basis_coordinates"], doc["basis"]))
            self.assertEqual([p[i] + rec["remainder"][i] for i in (0,1)], t)
        return doc

    def test_small_exhaustive_pairs(self):
        points = [list(x) for x in itertools.product(range(-2,3),repeat=2)]
        for a,b in itertools.combinations_with_replacement(points, 2):
            self.check([a,b],points)

    def test_degenerate_and_redundant(self):
        for gs in ([], [[0,0],[0,0]], [[6,9],[-4,-6],[0,0]],
                   [[0,-8],[0,12]], [[-12,0],[18,0]],
                   [[-4,-6],[8,0],[12,18],[0,0],[-4,-6]],
                   [[0,6],[10,15],[16,21],[30,-9]]):
            points = [list(t) for t in itertools.product(range(-6,7), repeat=2)]
            self.check(gs, points)

    def test_large_signed_coefficients(self):
        n = 10**160 + 7
        self.check([[n,1],[1,-n],[0,0]], [[1,-n],[-n*n+1,-2*n],[1,0]])

    def test_cli(self):
        cli = str(ROOT / "passport.py")
        def run(text):
            return subprocess.run([sys.executable,cli,"-"],input=text,text=True,capture_output=True)
        r = run((ROOT / "samples/sage-module.json").read_text())
        self.assertEqual(r.returncode,0)
        self.assertEqual(json.loads(r.stdout), json.loads((ROOT / "evidence/sage-module.json").read_text()))
        for text in ('{}','{"generators":[],"targets":[[1,true]]}',
                     '{"generators":[],"targets":[[1,0.1]]}','[', '{"generators":[],"targets":[],"targets":[]}'):
            r = run(text)
            self.assertEqual((r.returncode, r.stdout), (2, ""))
            self.assertNotIn("Traceback",r.stderr)


if __name__ == "__main__":
    unittest.main()

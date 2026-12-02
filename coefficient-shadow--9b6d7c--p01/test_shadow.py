import json
from itertools import combinations, permutations, product
from math import gcd
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from experiment import sweep
from homology import analyze, compare, determinant, determinantal_divisors, moore, signature
from oracle import enumerate_quotients

HERE = Path(__file__).resolve().parent


def example(name):
    return json.loads((HERE / "examples" / (name+".json")).read_text())


def permutation_det(matrix):
    total = 0
    for perm in permutations(range(len(matrix))):
        inversions = sum(a > b for a, b in combinations(perm, 2))
        term = (-1)**inversions
        for i, j in enumerate(perm):
            term *= matrix[i][j]
        total += term
    return total


def minor_oracle(matrix):
    result = [1]
    for k in range(1, min(len(matrix), len(matrix[0]))+1):
        values = []
        for rr in combinations(range(len(matrix)), k):
            for cc in combinations(range(len(matrix[0])), k):
                values.append(permutation_det([[matrix[r][c] for c in cc] for r in rr]))
        common = gcd(*values)
        if not common:
            break
        result.append(common)
    return result


class HomologyTest(unittest.TestCase):
    def test_surface_and_mixed_groups(self):
        expected = {
            "projective-plane": [(1, []), (0, [2]), (0, [])],
            "projective-delta": [(1, []), (0, [2]), (0, [])],
            "klein-bottle": [(1, []), (1, [2]), (0, [])],
            "torus": [(1, []), (2, []), (1, [])],
            "mixed-torsion": [(1, []), (0, [2, 6]), (0, [])],
        }
        for name, groups in expected.items():
            data = example(name)
            result = analyze(data, [2, 3, 5])
            self.assertEqual([(g["free_rank"], g["torsion_orders"]) for g in result["integral"]], groups)
            for p in (2, 3, 5):
                direct = enumerate_quotients(data["cells"], data["boundaries"], p)
                for counts, field in zip(direct, result["fields"][str(p)]["homology"]):
                    self.assertEqual(counts[-1], p**field["dimension"])

    def test_exhaustive_two_by_two_minors(self):
        for a, b, c, d in product(range(-2, 3), repeat=4):
            m = [[a,b],[c,d]]
            self.assertEqual(determinant(m), a*d-b*c)
            self.assertEqual(determinantal_divisors(m, 2), minor_oracle(m))

    def test_permutation_oracle_large_minors(self):
        for m in ([[0,4,0],[2,3,2],[6,1,1]],
                  [[0,-3,6,4],[0,0,5,7],[2,-1,3,4],[6,1,1,0]],
                  [[2,4,6,8],[1,2,3,4],[3,6,9,12]], [[3],[-6],[9]]):
            self.assertEqual(determinantal_divisors(m, len(m[0])), minor_oracle(m))
            if len(m) == len(m[0]):
                self.assertEqual(determinant(m), permutation_det(m))

    def test_tor_and_observation_collisions(self):
        h2 = analyze(moore(2), [2])["fields"]["2"]["homology"][2]
        self.assertEqual(h2, dict(dimension=1, free=0, tensor_torsion=0, tor_below=1))
        for a, b in ((2,4), (1,7), (0,30)):
            obs = [analyze(moore(i), [2,3,5]) for i in (a,b)]
            self.assertEqual(compare(*obs), (True, False))
        self.assertEqual(compare(*[analyze(moore(x), [7]) for x in (1,7)]), (False,False))

    def test_null_chain_groups_and_padding(self):
        data = {"cells":[0,2,0,1], "boundaries":[[],[[],[]],[]]}
        self.assertEqual(signature(analyze(data,[3])), ((0,2,0,1),))
        padded = {"cells":[1,1,1,1,1], "boundaries":[[[0]],[[2]],[[0]],[[1]]]}
        self.assertEqual(compare(analyze(moore(2),[2,3]),analyze(padded,[2,3])), (True,True))

    def test_errors(self):
        for data in (None, {}, {"cells":[1,True],"boundaries":[[[0]]]},
                     {"cells":[1,1],"boundaries":[[[1.5]]]}, {"cells":[1,2],"boundaries":[[[0]]]},
                     {"cells":[1,1,1],"boundaries":[[[2]],[[3]]]}):
            with self.assertRaises(ValueError):
                analyze(data, [2])
        for primes in ([], [0], [1], [4], [-3], [7,7], [65522]):
            with self.assertRaises(ValueError):
                analyze(moore(2), primes)

    def test_command_error_and_output(self):
        base = [sys.executable, "-B", str(HERE/"shadow.py"), str(HERE/"examples"/"degree-4.json")]
        ok = subprocess.run([*base, "--json", "--primes", "2"], capture_output=True, text=True)
        self.assertEqual(ok.returncode, 0)
        self.assertEqual(json.loads(ok.stdout)["results"][0]["integral"][1]["torsion_orders"], [4])
        bad = subprocess.run([*base, "--primes", "4"], capture_output=True, text=True)
        self.assertEqual(bad.returncode, 2)
        self.assertIn("supported prime", bad.stderr)

    def test_sweep_against_direct_pair_counts(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = sweep(24, [2,3,5], Path(tmp))
            for ps, n, _, n_pairs, _, a, b in result:
                primes = list(map(int, ps.split()))
                pairs = [(i,j) for j in range(2,n+1) for i in range(1,j)
                         if all((i%p == 0) == (j%p == 0) for p in primes)]
                self.assertEqual(n_pairs, len(pairs))
                self.assertEqual((a,b), pairs[0])


if __name__ == "__main__":
    unittest.main(verbosity=2)

import copy
import io
import itertools
import json
import math
from pathlib import Path
import random
import subprocess
import sys
import unittest
from contextlib import redirect_stdout

from ledger import calculate, trace
from smith import solve
from verify import verify


def minor_by_permutations(a, rows, cols):
    total = 0
    for p in itertools.permutations(range(len(cols))):
        inversions = sum(x > y for i,x in enumerate(p) for y in p[i+1:])
        total += (-1)**inversions * math.prod(a[r][cols[j]] for r,j in zip(rows,p))
    return total


def invariant_oracle(a,n):
    # gcd of all k-minors is the product of the first k invariants.
    divisors, previous = [], 1
    for k in range(1,min(len(a),n)+1):
        delta = math.gcd(*(minor_by_permutations(a,rs,cs)
                           for rs in itertools.combinations(range(len(a)),k)
                           for cs in itertools.combinations(range(n),k)))
        divisors.append(delta // previous if previous else 0)
        previous = delta
    return divisors


class IntegerLedger(unittest.TestCase):
    def test_diagonal_repair(self):
        p = {"A":[[6,0],[0,10]],"b":[1,10]}
        c = calculate(p)
        self.assertEqual(c["D"],[[2,0],[0,30]])
        self.assertEqual(c["result"]["kind"],"obstruction")
        self.assertEqual(c["result"]["remainder"],5)

    def test_original_dependency(self):
        p = {"A":[[1,2],[2,4],[3,6]],"b":[2,4,7]}
        c = calculate(p)
        self.assertEqual(c["result"]["modulus"],0)
        self.assertNotEqual(c["result"]["value"],0)

    def test_family(self):
        p = {"A":[[2,4,6],[0,6,6]],"b":[8,6]}
        c = calculate(p)
        x,k = c["result"]["particular"],c["result"]["basis"][0]
        expected = {tuple(xt) for xt in itertools.product(range(-4,5),repeat=3)
                    if [sum(i*j for i,j in zip(r,xt)) for r in p["A"]] == p["b"]}
        solutions = {tuple(i+t*j for i,j in zip(x,k)) for t in range(-10,11)}
        self.assertEqual(expected,{z for z in solutions if all(abs(i)<=4 for i in z)})

    def test_zero_shapes(self):
        for m,n in [(0,0),(0,3),(4,0),(2,4),(4,2)]:
            p = {"A":[[0]*n for _ in range(m)],"b":[0]*m,"columns":n}
            c = calculate(p)
            self.assertEqual(len(c["result"]["basis"]),n)
            self.assertEqual(c["rank"],0)
            if m:
                p["b"][-1] = 1
                self.assertEqual(calculate(p)["result"]["kind"],"obstruction")

    def test_large_and_negative(self):
        t = 10**150 + 7
        p = {"A":[[-t,t],[-2*t,2*t]],"b":[t,2*t]}
        c = calculate(p)
        self.assertEqual(c["D"],[[t,0],[0,0]])
        self.assertEqual(c["result"]["kind"],"affine")

    def test_all_625_small_two_by_two(self):
        for a,b,c,d in itertools.product(range(-2,3),repeat=4):
            mat = [[a,b],[c,d]]
            cert = calculate({"A":mat,"b":[1,-1]})
            self.assertEqual([cert["D"][i][i] for i in range(2)], invariant_oracle(mat,2))

    def test_180_seeded_rectangular_with_minor_oracle(self):
        rng = random.Random(71314)
        for t in range(180):
            m,n = rng.randrange(5), rng.randrange(5)
            a = [[rng.randrange(-9,10) for _ in range(n)] for _ in range(m)]
            if t % 3 == 0 and m > 1:
                a[-1] = [3*v for v in a[0]]
            x = [rng.randrange(-3,4) for _ in range(n)]
            b = [sum(i*j for i,j in zip(row,x)) for row in a]
            c = calculate({"A":a,"b":b,"columns":n})
            self.assertEqual(c["result"]["kind"],"affine")
            self.assertEqual([c["D"][i][i] for i in range(min(m,n))],invariant_oracle(a,n))

    def test_input_errors(self):
        for p in ({"A":[[True]],"b":[0]}, {"A":[[1],[]],"b":[0,0]},
                  {"A":[[1]],"b":[]},{"A":[[1.0]],"b":[0]},{"A":None,"b":[]},
                  {"A":[],"b":[],"columns":None},{"A":[],"b":[],"columns":-1},[]):
            with self.assertRaises(ValueError):
                calculate(p)

    def test_tampering_including_index_two_sublattice(self):
        p = {"A":[[2,4,6],[0,6,6]],"b":[8,6]}
        c = calculate(p)
        mutations = []
        for key in ["U","V","D"]:
            v = copy.deepcopy(c); v[key][0][0] += 1; mutations.append(v)
        v = copy.deepcopy(c); v["result"]["basis"][0] = [2*i for i in v["result"]["basis"][0]]; mutations.append(v)
        v = copy.deepcopy(c); v["result"]["particular"][0] += 1; mutations.append(v)
        for key,value in (("steps",c["steps"][:-1]),("steps",[["C","neg",-1]]),("steps",[["R","add",0,0,1]]),
                          ("steps",[["R","swap",True,1]]),("rank",True),("Ub",[]),("shape",[2,4])):
            v = copy.deepcopy(c); v[key] = value; mutations.append(v)
        for v in mutations:
            with self.assertRaises(ValueError):
                verify(p,v)

    def test_obstruction_tampering(self):
        p = {"A":[[4,0],[0,8]],"b":[2,5]}
        c = calculate(p)
        for key,value in (("row",9),("remainder",0),("value",True),("w",[0,1]),("modulus",1)):
            v = copy.deepcopy(c); v["result"][key] = value
            with self.assertRaises(ValueError):
                verify(p,v)

    def test_replay(self):
        p = {"A":[[2,4,6],[0,6,6]],"b":[8,6]}
        c = calculate(p)
        s = io.StringIO()
        with redirect_stdout(s):
            trace(p,c,2)
        self.assertIn("第 2 步",s.getvalue())
        self.assertNotIn("第 1 步",s.getvalue())
        with self.assertRaises(ValueError):
            trace(p,c,99)

    def test_invalid_step_leaves_output_empty(self):
        work = Path(__file__).resolve().parent
        p = subprocess.run([sys.executable,"ledger.py","solve","examples/family.json","--step","999"],
                           cwd=work,capture_output=True,text=True)
        self.assertEqual(p.returncode,2)
        self.assertEqual(p.stdout,"")
        self.assertIn("0 到 3",p.stderr)

    def test_standalone_cli_binding(self):
        work = Path(__file__).resolve().parent
        run = lambda args, **kw: subprocess.run([sys.executable,*args],cwd=work,capture_output=True,text=True,**kw)
        sol = run(["ledger.py","solve","examples/family.json","--json"])
        self.assertEqual(sol.returncode,0)
        sample = json.loads((work/"examples/family.cert.json").read_text())
        self.assertEqual(json.loads(sol.stdout),sample)
        self.assertEqual(run(["verify.py","examples/family.json","-"],input=sol.stdout).returncode,0)
        self.assertNotEqual(run(["verify.py","examples/residue.json","-"],input=sol.stdout).returncode,0)


if __name__ == "__main__":
    unittest.main(verbosity=2)

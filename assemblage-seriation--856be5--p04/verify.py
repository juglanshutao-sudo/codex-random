"""Independent direct-score checks and public-entry error regressions."""
import csv
import json
from itertools import permutations
import math
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

from model import Matrix, exact, generate, greedy, order_distance
from seriate import estimate


class Verification(unittest.TestCase):
    def test_exhaustive_reference(self):
        rng = random.Random(401)
        for n in range(2,8):
            matrix=Matrix(tuple("abcdef"),{str(i):rng.randrange(64) for i in range(n)})
            def manual(order):
                total=0
                for j in range(6):
                    flags=[matrix.rows[x]>>j & 1 for x in order]
                    trimmed="".join(map(str,flags)).strip("0")
                    total+=trimmed.count("0")
                return total
            pairs=[(manual(order),order) for order in permutations(matrix.rows) if order[0]<order[-1]]
            best=min(s for s,_ in pairs)
            self.assertEqual(exact(matrix),(best,[p for s,p in pairs if s==best]))

    def test_max_empty_and_single_occurrence(self):
        n=8
        matrix=Matrix(tuple(f"x{i}" for i in range(128)),{str(i):((1<<127) if i==0 else 0) for i in range(n)})
        best,sol=exact(matrix)
        self.assertEqual((best,len(sol)),(0,math.factorial(n)//2))
        self.assertEqual(greedy(matrix),greedy(Matrix(matrix.types,dict(reversed(list(matrix.rows.items()))))))

    def test_external_truth(self):
        m,truth,_=generate(31,"short",.18,.12)
        unchanged,orders=estimate(m)
        evaluated,order2=estimate(m,truth=truth[::-1])
        self.assertEqual(orders,order2)
        self.assertEqual(unchanged["representative"],evaluated["representative"])
        self.assertEqual(order_distance(truth,truth[::-1]),0)

    def test_errors(self):
        with tempfile.TemporaryDirectory() as directory:
            for number, (data,extra) in enumerate([
                ("id,x\nA,1\nB,\n",[]),("id,x\nA,1\nA,0\n",[]),("id,x\nA,1\nB,0\n",["--anchor","A","X"]),
                ("id,x\nA,1\nB,0\n",["--anchor","B","B"]),("id,x,x\nA,1,0\nB,0,1\n",[]),
                ("id,x\n"+"".join(f"{i},0\n" for i in range(9)),[])]):
                src=Path(directory)/f"{number}.csv"
                src.write_text(data)
                dest=Path(directory)/f"out{number}"
                r=subprocess.run([sys.executable,"seriate.py","solve",str(src),"--out",str(dest),*extra],capture_output=True)
                self.assertEqual(r.returncode,2)
                self.assertFalse(dest.exists())

    def test_known_anchors(self):
        m=Matrix.read("examples/chain.csv")
        result,sols=estimate(m,["Mica","Ochre"])
        self.assertEqual(result["representative"],("Mica","Fern","North","Ochre"))
        self.assertEqual(len(sols),1)


if __name__=="__main__":
    unittest.main(verbosity=2)

from decimal import Decimal
from fractions import Fraction as F
from itertools import product
from math import comb, prod
from pathlib import Path
import csv
import json
import subprocess
import sys
import tempfile
import unittest

from rare_count import Counts, ctx, real
from experiment import run


class Checks(unittest.TestCase):
    def test_enumeration_oracle(self):
        for n in range(11):
            p = ([F(0),F(1),F(3,7),F(1,100),F(999,1000)]*2)[:n]
            mass = [F(0)]*(n+1)
            for outcome in product((0,1), repeat=n):
                mass[sum(outcome)] += prod(q if bit else 1-q for bit,q in zip(outcome,p))
            model = Counts.build(p)
            for k in range(n+2):
                self.assertEqual(model.tail(k),sum(mass[k:]))

    def test_homogeneous_closed_form(self):
        for q in (F(1,7),F(1,2),F(9,10)):
            n=24
            weights=[comb(n,k)*q**k*(1-q)**(n-k) for k in range(n+1)]
            model=Counts.build([q]*n)
            for k in range(n+1):
                self.assertEqual(model.tail(k),sum(weights[k:]))

    def test_degenerate_and_permutation(self):
        for p,k,t in (([],0,1),([],1,0),([0,1,1],2,1),([0,1,1],3,0)):
            exact,_,normal=Counts.build(p).estimates(k)
            self.assertEqual((exact,normal),(t,t))
        p=[F(2,3),F(0),F(1,4)]
        self.assertEqual(Counts.build(p).suffix,Counts.build(p[::-1]).suffix)

    def test_small_tail_is_positive(self):
        m=Counts.build(["1e-12"]*32)
        report=m.report(32)
        self.assertEqual(m.tail(32),F(1,10**384))
        for key in ("exact","normal_cc","poisson"):
            self.assertGreater(Decimal(report[key]),0)
        self.assertIsNone(m.report(33)["poisson_relative_error"])

    def test_unweighted_poisson_series(self):
        m=Counts.build([F(1,2)]*6)
        for k in (1,2,8,16):
            direct=ctx.exp(-3)*sum(ctx.mpf(3)**j/ctx.factorial(j) for j in range(k,120))
            self.assertLess(abs(m.estimates(k)[1]-direct),ctx.mpf("1e-48"))

    def test_inputs(self):
        for p in ([True],["2"],["-0.5"],["NaN"],["1/0"],["1e999999999"],[0]*257,{}):
            with self.assertRaises(ValueError):
                Counts.build(p)
        m=Counts.build([0])
        with self.assertRaises(ValueError):
            m.tail(1.2)
        with self.assertRaises(ValueError):
            m.estimates(10001)

    def test_cli(self):
        cmd=[sys.executable, str(Path(__file__).with_name("rare_count.py")), "-", "2"]
        good=subprocess.run(cmd,input=b'[0.2,"1/3"]',capture_output=True)
        self.assertEqual(good.returncode,0,good.stderr)
        self.assertEqual(json.loads(good.stdout)["thresholds"][0]["exact_fraction"],"1/15")
        bad=subprocess.run(cmd,input=b'[true]',capture_output=True)
        self.assertEqual(bad.returncode,2)
        self.assertNotIn(b"Traceback",bad.stderr)

    def test_full_export_reproducibility(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)
            result=run(path)
            self.assertEqual((result["profiles"],result["thresholds"]),(45,2565))
            for name in ("result.json","profiles.csv","thresholds.csv"):
                fixture=Path(__file__).parent/"evidence"/name
                self.assertEqual((path/name).read_bytes(),fixture.read_bytes())


if __name__=="__main__":
    unittest.main()

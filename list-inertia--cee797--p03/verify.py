"""Independent oracles and actual command-line round trips."""
import csv
import json
import random
import subprocess
import sys
import tempfile
import unittest
from fractions import Fraction as F
from itertools import permutations
from pathlib import Path

from model import Chain, finite, normalized, simulate
from pilot import enumerate_cost

ROOT = Path(__file__).resolve().parent


class Oracles(unittest.TestCase):
    def test_complete_words(self):
        checks = 0
        for initial in [(0,1,2), (2,1,0)]:
            for rho in [F(0), F(1,2), F(9,10), F(1)]:
                curves, _ = finite((6,3,1), rho, initial, 6)
                for t in range(1,7):
                    total, *expected = enumerate_cost([6,3,1],rho,initial,t)
                    self.assertEqual(total,1)
                    self.assertEqual([sum(curves[r][:t])/t for r in ("mtf","transpose")],expected)
                    checks += 1
        self.assertEqual(checks,48)

    def test_all_one_symbol_at_every_position(self):
        for k in range(1,6):
            w = [int(i==k-1) for i in range(5)]
            c, lim = finite(w,F(3,5),tuple(range(5)),7,True)
            self.assertEqual(c["mtf"],[k]+[1]*6)
            self.assertEqual(c["transpose"],[max(1,k-i) for i in range(7)])
            self.assertEqual(lim,{"mtf":1,"transpose":1})

    def test_iid_refresh_stationary_mtf_identity(self):
        # In stationary MTF, each other item's chance of preceding i is wj/(wi+wj).
        for w in [(6,3,1), (2,0,5), (1,), (1,1,1,1)]:
            extra = sum(F(wi*wj,sum(w)*(wi+wj)) for i,wi in enumerate(w)
                        for j,wj in enumerate(w) if i != j and wi*wj)
            for rho in [F(0), F(3,5), F(1)]:
                _, limit = finite(w,rho,tuple(range(len(w))),6,True)
                self.assertEqual(limit["mtf"], 1+(1-rho)*extra)

    def test_two_elements_tie_and_balance(self):
        for order in permutations((0,1)):
            costs, _ = finite((3,1),F(2,3),order,20)
            self.assertEqual(costs["mtf"],costs["transpose"])
        for r in ("mtf","transpose"):
            chain = Chain((6,3,1),F(2,7),(2,1,0),r)
            self.assertEqual(sum(chain.first),chain.start_denominator)
            for edges in chain.edges:
                self.assertEqual(sum(x[1] for x in edges), chain.denominator)

    def test_sampling_replay(self):
        w = normalized([".6","3/10",".1"])
        self.assertEqual(w,(6,3,1))
        args = (w,F(3,4),(2,1,0),50)
        self.assertEqual(simulate(*args,random.Random(4)),simulate(*args,random.Random(4)))
        totals, counts, _, trace = simulate(*args,random.Random(4))
        self.assertEqual(sum(counts),50)
        self.assertEqual(totals,[sum(row[i] for row in trace) for i in (1,2,3)])
        _, counts, repeats, _ = simulate(w,F(1),(2,1,0),50,random.Random(3))
        self.assertEqual(max(counts),50)
        self.assertEqual(repeats,49)

    def test_constant_sample_and_proved_constant_paths(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as temp:
            for mode in ("both", "sample"):
                for weights, expected in [("9998,1,1","no_sample_variation"),("3,1","proved_constant"),
                                          ("0,0,1","proved_constant")]:
                    out = Path(temp)/(mode+weights)
                    cmd = [sys.executable,"-B",str(ROOT/"experiment.py"),"--out",str(out),
                           "--mode",mode,"--weights",weights,"--rho","1","--steps","3",
                           "--replicates","512","--seed","8306"]
                    subprocess.run(cmd,check=True,capture_output=True)
                    with (out/"summary.csv").open() as stream:
                        row = next(csv.DictReader(stream))
                    self.assertEqual(row["ci_status"],expected)
                    if expected == "no_sample_variation":
                        self.assertEqual(row["approx_ci95_low"],"")
                        self.assertEqual(row["approx_ci95_high"],"")
                        self.assertEqual(float(row["paired_se"]),0)
                        self.assertLess(float(row["bounded_ci95_low"]),-1/30000)
                        self.assertGreater(float(row["bounded_ci95_high"]),0)
                    else:
                        truth = 0 if weights == "3,1" else -1/3
                        self.assertEqual(float(row["bounded_ci95_low"]),truth)
                        self.assertEqual(float(row["bounded_ci95_high"]),truth)

    def test_literature_stationary_baseline(self):
        for rho, expected in [(F(0),(F(241,140),F(67,40))),
                              (F(1,2),(F(381,280),F(377,270)))]:
            _, values = finite((6,3,1),rho,(0,1,2),60,True)
            self.assertEqual((values["mtf"],values["transpose"]),expected)

    def test_cli_roundtrip(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as temp:
            out = Path(temp)/"case"
            cmd = [sys.executable,"-B",str(ROOT/"experiment.py"),"--out",str(out),"--limit",
                   "--steps","60","--replicates","10","--rho","0,1/2,1"]
            subprocess.run(cmd,check=True,capture_output=True)
            with (out/"summary.csv").open() as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows),3)
            self.assertGreater(float(rows[0]["exact_gap"]),0)
            self.assertLess(float(rows[1]["exact_gap"]),0)
            cross = json.loads((out/"crossings.json").read_text())["strict_sign_changes"][0]
            self.assertEqual((cross["lo_sign"],cross["hi_sign"]),(1,-1))
            failure = subprocess.run(cmd,capture_output=True,text=True)
            self.assertNotEqual(failure.returncode,0)
            self.assertIn("output path exists",failure.stderr)

    def test_sample_only_and_bad_inputs(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as temp:
            out = Path(temp)/"sim"
            cmd = [sys.executable,"-B",str(ROOT/"experiment.py"),"--out",str(out)]
            for args in [["--weights","0,0"],["--rho","1.1"],["--initial","1,2,2"],["--steps","0"]]:
                self.assertNotEqual(subprocess.run(cmd+args,capture_output=True).returncode,0)
                self.assertFalse(out.exists())
            subprocess.run(cmd+["--mode","sample","--weights","1,1,1,1,1,1,1",
                                "--rho","1/4","--replicates","2"],check=True,capture_output=True)
            self.assertFalse((out/"crossings.json").exists())
            with (out/"summary.csv").open() as f:
                row = next(csv.DictReader(f))
            self.assertEqual(row["exact_gap"],"")
            self.assertTrue(row["sample_gap"])


if __name__ == "__main__":
    unittest.main(verbosity=2)

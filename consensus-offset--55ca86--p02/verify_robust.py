"""Independent replay of stored witnesses, tie calibration, and common drift."""
import csv
import json
from pathlib import Path
from statistics import median
import unittest

import numpy as np
from robust_study import cutoff

ROOT = Path(__file__).resolve().parent/"evidence/v3/robust"


def read_rows(file):
    with (ROOT/file).open() as stream:
        return list(csv.DictReader(stream))


class RobustHoldout(unittest.TestCase):
    def test_witnesses_by_literal_medians(self):
        rules = {(r["family"],int(r["n"]),r["method"]):r for r in read_rows("cutoffs.csv")}
        witnesses = json.loads((ROOT/"witnesses.json").read_text())
        self.assertEqual(len(witnesses),9)
        for ex in witnesses:
            labs, j = ex["readings"], ex["lab_index"]
            for m, center in [("median_in",median(labs)),("median_out",median(labs[:j]+labs[j+1:]))]:
                val=abs(labs[j]-center)
                self.assertEqual(val,ex["scores"][m])
                r=rules[ex["family"],len(labs),m]
                q,gamma=float(r["cutoff"]),float(r["tie_probability"])
                self.assertEqual(val > q or (val == q and ex["tie_uniform"] < gamma),ex["flags"][m])
            self.assertNotEqual(*ex["flags"].values())

    def test_discrete_randomization(self):
        # Ten zero scores, ten ties at two; alpha 1/8 needs a quarter of those ties.
        q, prob, gt, ge = cutoff(np.array([0.]*10+[2.]*10),.125)
        self.assertEqual((q,prob,gt,ge),(2.0,.25,0.0,.5))
        for row in read_rows("cutoffs.csv"):
            gt,ge,gamma,target=(float(row[k]) for k in ("training_rate_gt","training_rate_ge","tie_probability","target"))
            self.assertAlmostEqual(gt+(ge-gt)*gamma,target)

    def test_common_shift_vs_null(self):
        rates={(r["family"],int(r["n"]),int(r["k"]),r["method"]):float(r["rate"]) for r in read_rows("holdout.csv")
               if r["k"]=="0" or r["k"]==r["n"]}
        for (family,n,k,m),val in rates.items():
            if k==0 and m!="external":
                self.assertAlmostEqual(rates[family,n,n,m]+val,1.0)


if __name__=="__main__":
    unittest.main(verbosity=2)

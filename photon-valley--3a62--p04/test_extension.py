import csv
import gzip
import json
import unittest
from pathlib import Path

import numpy as np

from extension import PRIMARY, WIDTHS, fixed_width, reference_cutoffs
from valley import METHODS, evaluate

OUT = Path(__file__).parent/"extension"


class ExtensionTests(unittest.TestCase):
    def test_frozen_calibration_and_width_conditioning(self):
        with gzip.open(PRIMARY/"trials.csv.gz","rt") as f:
            rows = [r for r in csv.DictReader(f) if r["budget"] == "120" and r["cohort"] in ("0","1")]
        cal = [r for r in rows if r["cohort"] == "0"]
        thresholds = json.loads((PRIMARY/"thresholds.json").read_text())["120"]
        for method in METHODS:
            self.assertEqual(tuple(thresholds[method]), sorted((float(r[method]),float(r["tie"])) for r in cal)[949])
        splits = []
        for width in WIDTHS:
            group = [r for r in rows if r["cohort"] == "1" and float(r["sigma"]) == width]
            rejected = sum((float(r["reuse"]),float(r["tie"])) > tuple(thresholds["reuse"]) for r in group)
            splits.append((rejected,len(group)))
        self.assertEqual(splits,[(6,356),(2,318),(32,326)])
        self.assertEqual(sum(hit for hit,_ in splits),40)

    def test_review_calibration_sensitivity(self):
        with (OUT/"audit_rates.csv").open() as f:
            rows = [r for r in csv.DictReader(f) if r["calibration"]=="fresh8000"]
        for gap, expected in [(0,[40,40,56]),(8,[354,483,175])]:
            self.assertEqual([int(r["triggers"]) for r in rows if int(r["gap"])==gap],expected)

    def test_width_grid_and_paired_data(self):
        with (OUT/"width_rates.csv").open() as f:
            rates = list(csv.DictReader(f))
        self.assertEqual(len(rates), 2*3*6*2*3)
        key = ("120","3.5","8")
        selected = [r for r in rates if (r["budget"],r["sigma"],r["gap"])==key]
        with gzip.open(OUT/"width_scores.csv.gz","rt") as f:
            raw = [r for r in csv.DictReader(f) if (r["budget"],r["sigma"],r["gap"])==key]
        a,b,u = fixed_width(120,1,8,2,400)
        score,_ = evaluate(a[:1],b[:1])
        self.assertEqual(float(raw[0]["tie"]),u[0])
        np.testing.assert_array_equal(score[0],[float(raw[0][m]) for m in METHODS])
        mixed = json.loads((PRIMARY/"thresholds.json").read_text())["120"]
        known = json.loads((OUT/"width_thresholds.json").read_text())["120"]["3.5"]
        for r in selected:
            method = r["method"]
            cut = (mixed if r["calibration"]=="mixed" else known)[method]
            decisions = [(float(x[method]),float(x["tie"])) > tuple(cut) for x in raw]
            self.assertEqual((sum(decisions),len(decisions)), (int(r["triggers"]),int(r["n"])))
            self.assertLessEqual(float(r["lo95"]),float(r["rate"]))
            self.assertGreaterEqual(float(r["hi95"]),float(r["rate"]))

    def test_width_calibration_rank_for_tied_data(self):
        scores = np.ones((999,3))
        u = np.random.default_rng(2).permutation(999).astype(float)/1000
        self.assertEqual(reference_cutoffs(scores,u),{m:[1.,.949] for m in METHODS})

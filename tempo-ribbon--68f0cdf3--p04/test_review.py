import csv
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from alignment import linear, dtw

HERE = Path(__file__).resolve().parent


class CostRangeTests(unittest.TestCase):
    def test_unrepresentable_optima(self):
        for fn in (dtw, linear):
            for x,y in [([1e200],[0.]),([1e308],[-1e308]),([1.e154]*3,[0.]*3)]:
                with self.subTest(method=fn.__name__, values=x):
                    with self.assertRaisesRegex(ValueError,"finite float"):
                        fn(x,y)

    def test_extreme_off_path_cost_and_trivial_constant(self):
        x = [1e308,-1e308,1e308]
        self.assertEqual(dtw(x,x).path,[(0,0),(1,1),(2,2)])
        self.assertEqual(dtw(x,x).squared_cost, 0)
        for method in (dtw,linear):
            self.assertEqual(method([1e308],[1e308]).squared_cost,0)

    def test_cli_error_and_recovery(self):
        with TemporaryDirectory() as folder:
            trace = Path(folder)/"observations.csv"
            for contents, expected in [("1e200,0","finite float"), ("NaN,0","finite"),
                                       ("0,","row 2")]:
                trace.write_text("reference,query\n"+contents+"\n")
                run = subprocess.run([sys.executable,"-B",str(HERE/"run.py"),"align",str(trace)],
                                     capture_output=True,text=True)
                self.assertEqual(run.returncode,2)
                self.assertIn(expected,run.stderr)
                self.assertNotIn("Traceback",run.stderr)
                self.assertEqual(run.stdout,"")
            trace.write_text("reference,query\n1,1\n2,2\n")
            run = subprocess.run([sys.executable,"-B",str(HERE/"run.py"),"align",str(trace)],
                                 capture_output=True,text=True,check=True)
            self.assertEqual(json.loads(run.stdout)["path"], [[0,0],[1,1]])


class CrossoverTests(unittest.TestCase):
    def test_waveform_and_both_noise_streams_are_paired(self):
        from math import isclose
        from experiment import Case, LENGTH, SEEDS, acquire
        for seed in SEEDS:
            noisy = Case("chirp", 6, .12, seed)
            clean = Case("chirp", 6, 0, seed)
            x_pos, y_pos, g_pos = acquire(noisy, direction=1)
            x_neg, y_neg, g_neg = acquire(noisy, direction=-1)
            _, clean_pos, _ = acquire(clean, direction=1)
            _, clean_neg, _ = acquire(clean, direction=-1)
            self.assertEqual(x_pos, x_neg)
            for j in range(LENGTH):
                self.assertAlmostEqual(g_pos[j] + g_neg[j], 2 * j, places=12)
                self.assertTrue(isclose(y_pos[j] - clean_pos[j], y_neg[j] - clean_neg[j],
                                        rel_tol=0, abs_tol=8e-16))
            self.assertEqual(acquire(noisy), acquire(noisy, direction=noisy.direction))

    def test_replay_all_v3_scores_from_raw_observations(self):
        import gzip
        from collections import defaultdict
        from statistics import fmean
        from experiment import METHODS, align
        root = HERE/"evidence/directions"
        cases = defaultdict(list)
        with gzip.open(root/"direction-sensors.csv.gz", "rt") as f:
            for row in csv.DictReader(f):
                key = (int(row["drift"]), float(row["noise"]), int(row["seed"]))
                self.assertEqual(int(row["j"]), len(cases[key]))
                cases[key].append(row)
        self.assertEqual(len(cases), 24)
        with (root/"direction-pairs.csv").open() as f:
            pairs = list(csv.DictReader(f))
        self.assertEqual(len(pairs), 120)
        seen = set()
        for row in pairs:
            key = (int(row["drift"]), float(row["noise"]), int(row["seed"]))
            method = row["method"]
            self.assertNotIn((key, method), seen)
            seen.add((key,method))
            data = cases[key]
            self.assertEqual(len(data),96)
            x = [float(r["reference"]) for r in data]
            for sign in ("pos", "neg"):
                y = [float(r["query_"+sign]) for r in data]
                g = [float(r["truth_"+sign]) for r in data]
                result = align(x, y, method)
                mae = fmean(abs(m-t) for m,t in zip(result.reference_times(96),g))
                self.assertAlmostEqual(mae,float(row["mae_"+sign]))
                self.assertAlmostEqual(result.squared_cost,float(row["cost_"+sign]))
                self.assertEqual(result.cells,int(row["cells_each"]))
            self.assertAlmostEqual(float(row["delta_pos_minus_neg"]),
                                   float(row["mae_pos"])-float(row["mae_neg"]))
        self.assertEqual(seen, {(key,method) for key in cases for method in METHODS})
        with (root/"direction-summary.csv").open() as f:
            summary = list(csv.DictReader(f))
        self.assertEqual(len(summary), 10)
        for row in summary:
            selected = [p for p in pairs if (p["drift"],p["noise"],p["method"]) ==
                        (row["drift"],row["noise"],row["method"])]
            differences = [float(p["delta_pos_minus_neg"]) for p in selected]
            self.assertEqual(len(differences),int(row["pairs"]))
            self.assertAlmostEqual(fmean(differences),float(row["mean_delta"]))
            self.assertEqual(sum(d > 1e-12 for d in differences),int(row["higher_pos"]))
            self.assertEqual(sum(d < -1e-12 for d in differences),int(row["higher_neg"]))

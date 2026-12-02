import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import numpy as np

from experiment import build_system, solve
from sensitivity import CAPS, extremes, load_rows, paired_outcomes


class FollowupTests(unittest.TestCase):
    def test_last_product_cases_from_independent_exact_review(self):
        d, b, matrix = build_system(16, 2, 0)
        last_x = None
        for cap, stop, refreshes, success in [(286,"budget_before_refresh",0,0),
                                               (287,"budget",1,0), (288,"recursive_target",1,1)]:
            x, row = solve(matrix,d,b,"late1",1e-5,cap)
            self.assertEqual((row["products"],row["stop"],row["refreshes"],row["success"]),
                             (cap,stop,refreshes,success))
            if cap == 287:
                np.testing.assert_array_equal(x,last_x)
            last_x = x
            self.assertGreater(row["final_score_seconds"], 0)
            self.assertEqual(row["diagnostic_seconds"], 0)
            self.assertEqual(row["solver_seconds"], row["observed_wall_seconds"])

    def test_new_seed_range_and_trace_endpoint_equivalence(self):
        with tempfile.TemporaryDirectory() as temp:
            command = [sys.executable, "-B", "experiment.py", "--grids","3", "--spreads","0",
                       "--seed-start","42", "--seeds","3","--bootstrap","10"]
            for mode in ("all","first"):
                target = Path(temp)/mode
                subprocess.run(command+["--trace",mode,"--out",str(target)], check=True, capture_output=True)
                report = json.loads((target/"report.json").read_text())["configuration"]
                self.assertEqual(report["trace_seeds"], [42,43,44] if mode=="all" else [42])
            for full, sampled in zip(load_rows(Path(temp)/"all"),load_rows(Path(temp)/"first"),strict=True):
                self.assertEqual(full["true_rel"],sampled["true_rel"])
                self.assertIn(int(full["seed"]),range(42,45))
                self.assertGreater(float(full["diagnostic_seconds"]),0)
                self.assertGreater(float(full["final_score_seconds"]),0)
                if int(sampled["seed"]) != 42:
                    self.assertEqual(float(sampled["diagnostic_seconds"]),0)
                    self.assertGreater(float(sampled["final_score_seconds"]),0)
            run = subprocess.run(command+["--seed-start",str(2**32-1),"--out",temp+"/bad"],capture_output=True)
            self.assertEqual(run.returncode,2)
            self.assertFalse((Path(temp)/"bad").exists())

    def test_full_trajectory_archive(self):
        data = Path("verification")
        report = json.loads((data/"full-trace-audit.json").read_text())
        with Path("evidence/runs.csv").open() as f:
            primary = list(csv.DictReader(f))
        self.assertEqual(report["tracked_trajectories"],len(primary))
        self.assertEqual(report["trace_records"],sum(1+int(r["products"]) for r in primary))
        digest = hashlib.sha256((data/"full-traces.csv.gz").read_bytes()).hexdigest()
        self.assertEqual(digest,report["compressed_trace_sha256"])

    def test_holdout_budgets_and_paired_contrast(self):
        with Path("sensitivity/budgets.csv").open() as f:
            summaries = list(csv.DictReader(f))
        self.assertEqual([int(s["cap"]) for s in summaries],list(CAPS))
        outcomes = {}
        for summary in summaries:
            cap = int(summary["cap"])
            dest = Path("sensitivity")/f"cap-{cap}"
            rows = load_rows(dest)
            outcomes[cap] = paired_outcomes(rows)
            self.assertEqual(len(outcomes[cap]),256)
            self.assertEqual({int(r["seed"]) for r in rows},set(range(32,64)))
            for r in rows:
                self.assertLessEqual(int(r["products"]),cap)
                self.assertEqual(int(r["products"]),int(r["steps"])+int(r["refreshes"]))
                self.assertEqual(int(r["success"]),float(r["true_rel"])<=1e-5)
            diff = sum(p["early10"]-p["late1"] for p in outcomes[cap].values())/256
            self.assertAlmostEqual(float(summary["effect_pp"]),100*diff)
            verdict = json.loads((dest/"report.json").read_text())["verdict"]
            self.assertEqual(verdict,"refuted" if cap==500 else "exploratory_budget")
        contrast = extremes(outcomes[CAPS[0]],outcomes[CAPS[-1]])
        archived = json.loads(Path("sensitivity/extremes.json").read_text())
        for k in contrast:
            self.assertEqual(contrast[k],archived[k])
        with self.assertRaises(ValueError):
            extremes({},outcomes[CAPS[-1]])


if __name__ == "__main__":
    unittest.main()

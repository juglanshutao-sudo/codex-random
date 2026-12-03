"""Run numerical and public-CLI regression checks."""
import csv
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import numpy as np

from torsion import Case, analyze, crossing, series_J
from stages.v0 import square

ROOT = Path(__file__).resolve().parent
EXAMPLE = json.loads((ROOT/"examples/rectangle.json").read_text())


def case(**changes):
    return Case.parse(EXAMPLE|changes)


class Science(unittest.TestCase):
    def test_source_values_and_tail(self):
        for r, published in [(1,0.1406),(2,0.2287)]:
            j, bound = series_J(r,1)
            self.assertLess(abs(j/r-published), 5e-5)
            more, _ = series_J(r,1,2048)
            self.assertTrue(0 <= j-more <= bound)

    def test_dense_probe_discrete_solution(self):
        for n in [2,4,8]:
            direct_peak,direct_j = square(n)
            report, field = analyze(case(side_x_mm=1,side_y_mm=1,intervals_short=n))
            self.assertAlmostEqual(field.max(),direct_peak,places=13)
            self.assertAlmostEqual(report["methods"]["finite_difference"]["J_mm4"],direct_j,places=13)
            self.assertLess(report["discrete_relative_residual_inf"],1e-12)

    def test_transpose_and_scale(self):
        base, field = analyze(case(side_x_mm=13))
        swap, other = analyze(case(side_x_mm=10,side_y_mm=13))
        scaled, larger = analyze(case(side_x_mm=39,side_y_mm=30))
        np.testing.assert_allclose(field.T,other,atol=1e-12)
        np.testing.assert_allclose(field*9,larger,atol=1e-12)
        for key, row in base["methods"].items():
            self.assertAlmostEqual(swap["methods"][key]["J_mm4"]/row["J_mm4"],1)
            self.assertAlmostEqual(scaled["methods"][key]["J_mm4"]/row["J_mm4"],81)

    def test_metrics_and_units(self):
        for torque in [0,-7]:
            report,_ = analyze(case(torque_nm=torque))
            for row in report["methods"].values():
                predicted = torque*1000*EXAMPLE["length_mm"]/(26000*row["J_mm4"])
                self.assertAlmostEqual(row["twist_rad"],predicted)
                if torque:
                    self.assertAlmostEqual((1+row["twist_relative_error"])*(1+row["J_relative_error"]),1)
                else:
                    self.assertIsNone(row["twist_relative_error"])

    def test_boundaries_and_crossing(self):
        for bad in [dict(side_y_mm=0),dict(intervals_short=True),dict(length_mm=float("inf")),
                    dict(side_x_mm=1e7,side_y_mm=0.1),dict(intervals_short=4.9)]:
            with self.assertRaises(ValueError):
                case(**bad)
        self.assertFalse(crossing([1,2],lambda r:0.5,0.05,1e-7))
        self.assertEqual(len(crossing([1,2,3,4],lambda r:math.cos((r-1)*math.pi),0,1e-7)),2)


class PublicEntry(unittest.TestCase):
    def test_export_reopen_and_scan(self):
        with tempfile.TemporaryDirectory(prefix="torsion-test-", dir=ROOT) as tmp:
            out = Path(tmp)
            def run(*args, good=True):
                proc = subprocess.run([sys.executable,str(ROOT/"cli.py"),*map(str,args)],
                                      capture_output=True,text=True)
                self.assertEqual(proc.returncode,0 if good else 2,proc.stderr)
            casepath = ROOT/"examples/rectangle.json"
            run("solve",casepath,"--out",out/"first")
            run("solve",out/"first/case.json","--out",out/"second")
            for name in ["case.json","solution.json","field.csv"]:
                self.assertEqual((out/"first"/name).read_bytes(),(out/"second"/name).read_bytes())
            with (out/"first/field.csv").open() as f:
                nodes = list(csv.DictReader(f))
            self.assertEqual(len(nodes),17*9)
            integral = 2*(20/16)*(10/8)*sum(float(row["prandtl_phi_mm2"]) for row in nodes)
            report = json.loads((out/"first/solution.json").read_text())
            self.assertAlmostEqual(integral, report["methods"]["finite_difference"]["J_mm4"],places=9)
            run("sweep","--out",out/"study")
            summary = json.loads((out/"study/summary.json").read_text())
            self.assertEqual(summary["cases"],48)
            with (out/"study/raw.csv").open() as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(len({(r["aspect_ratio"],r["short_intervals"],r["method"]) for r in rows}),192)
            self.assertEqual(summary["threshold_5pct_status"],"single")
            lo,hi = summary["threshold_5pct_brackets"][0]["refined_bracket"]
            self.assertLessEqual(hi-lo,1e-7)
            self.assertGreater((lo/3)/series_J(lo,1)[0]-1,0.05)
            self.assertLessEqual((hi/3)/series_J(hi,1)[0]-1,0.05)
            invalid = out/"invalid.json"
            invalid.write_text(json.dumps(EXAMPLE|{"shear_gpa":0}))
            run("solve",invalid,"--out",out/"failed",good=False)
            self.assertFalse((out/"failed").exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)

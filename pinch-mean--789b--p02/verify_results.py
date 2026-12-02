"""Cross-check numerical files re-opened from disk and exercise problem boundaries."""
from pathlib import Path
import csv
import math
import sys
import tempfile
import unittest

import numpy as np
from PIL import Image
from exchanger import Case, analytic, case_run, numerical, read_segments
from lmtd import logmean

evidence = Path(sys.argv.pop(1))


class Evidence(unittest.TestCase):
    def read(self, filename):
        with (evidence/filename).open(newline="") as f:
            return list(csv.DictReader(f))

    def test_sweep(self):
        rows = self.read("sweep.csv")
        self.assertEqual(len(rows), 352)
        for row in rows:
            ch, cc = float(row["Ch_W_K"]), float(row["Cc_W_K"])
            scale = min(ch, cc)*80
            exact = float(row["Q_ntu_W"])
            self.assertLessEqual(abs(exact - float(row["Q_lm_W"])), 1e-12*scale)
            for method in ("Q_hot_W", "Q_cold_W", "Q_fv_W"):
                self.assertLess(abs(float(row[method])-exact)/scale, 1e-5)
            self.assertLess(float(row["max_cell_residual_W"])/scale, 1e-12)
            self.assertGreaterEqual(float(row["am_error_pct"]), 0.)

    def test_published_points_and_direction(self):
        for flow, reference in (("parallel", 0.5881156068417585), ("counter", 0.9206703686051108)):
            row = analytic(Case(flow, 100., 20., 700., 1000., ((1.,3500.),)))
            self.assertAlmostEqual(reference, row["effectiveness"], places=14)
            p = self.read("profile-"+flow+".csv")
            self.assertEqual(float(p[0]["hot_C"]), 100.)
            self.assertEqual(float(p[0 if flow=="parallel" else -1]["cold_C"]), 20.)
            self.assertAlmostEqual(float(p[-1]["cumulative_duty_W"]), row["Q_ntu_W"], delta=.12)
            self.assertEqual(len(p), 129)

    def test_grid_convergence(self):
        rows = self.read("convergence.csv")
        for flow in ("counter", "parallel"):
            errors = [float(row["fv_error_fraction_of_Qmax"]) for row in rows if row["flow"] == flow]
            for coarse, fine in zip(errors, errors[1:]):
                self.assertTrue(3.8 < coarse/fine < 4.2)

    def test_segment_reallocation_and_flat_zone(self):
        rows = self.read("profile-zones.csv")
        flat = [r for r in rows if .25 <= float(r["area_fraction"]) <= .375]
        self.assertGreater(len(flat), 20)
        for key in ("cold_C", "hot_C", "cumulative_duty_W"):
            self.assertLess(max(float(r[key]) for r in flat)-min(float(r[key]) for r in flat), 1e-7)
        uniform = Case("counter",100.,20.,700.,1000.,((4.,500.),))
        expected, p = case_run(uniform,256)
        zone = self.read("zones.csv")[0]
        self.assertAlmostEqual(float(zone["Q_ntu_W"]), expected["Q_ntu_W"])
        self.assertLess(abs(float(zone["Q_fv_W"])-expected["Q_fv_W"]), 1.)
        self.assertGreater(abs(float(rows[64]["hot_C"])-p["hot_C"][64]), 2.)

    def test_extremes(self):
        for hot, ua in ((20., 1.), (100., 0.)):
            case = Case("counter", hot, 20., 700., 700., ((1.,ua),))
            row, profile = case_run(case, 64)
            self.assertEqual(row["Q_fv_W"], 0.)
            self.assertIsNone(row["am_error_pct"])
            np.testing.assert_allclose(profile["hot_C"], hot)
        equal = analytic(Case("counter", 100., 20., 700., 700., ((1.,70000.),)))
        self.assertAlmostEqual(equal["Q_ntu_W"], 80*700*100/101)
        self.assertEqual(equal["left_gap_K"], equal["right_gap_K"])
        tight = analytic(Case("parallel", 100., 20., 700., 700., ((1.,70000.),)))
        self.assertEqual(tight["Th_out_C"], tight["Tc_out_C"])
        self.assertGreater(tight["right_gap_K"], 0.)
        near = analytic(Case("counter",100.,20.,700.,700.00000001,((1.,3500.),)))
        self.assertTrue(0 < near["am_error_pct"] < 1e-18)
        swapped = analytic(Case("counter", 100., 20., 1000., 700., ((1.,3500.),)))
        self.assertLess(swapped["left_gap_K"], swapped["right_gap_K"])

    def test_invalid(self):
        for a,b in [(0,1), (-1,2), (math.nan,30), (20,math.inf)]:
            with self.assertRaises(ValueError):
                logmean(a,b)
        for case in [Case("bad",100,20,1,2,((1,1),)), Case("counter",0,1,1,2,((1,1),)),
                     Case("counter",100,20,0,2,((1,1),)), Case("parallel",100,20,1,2,((1,101),)),
                     Case("parallel",100,20,1,2,((1,math.nan),))]:
            with self.assertRaises(ValueError):
                analytic(case)
        with self.assertRaises(ValueError):
            numerical(Case("parallel",100,20,700,1000,((1,1),)),0)
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"bad.csv"
            for contents in ["wrong,keys\n1,2\n", "area_m2,U_W_m2K\n1\n", "area_m2,U_W_m2K\n1,2,3\n"]:
                path.write_text(contents)
                with self.assertRaises(ValueError):
                    read_segments(path)

    def test_raster_exports(self):
        for filename in ("bias-map.png","temperature.png"):
            with Image.open(evidence/filename) as im:
                im.load()
                self.assertEqual(im.format, "PNG")
                self.assertGreater(im.width, 1000)
                self.assertGreater(len(im.resize((100,100)).getcolors(10000)), 60)


if __name__ == "__main__":
    unittest.main(verbosity=2)

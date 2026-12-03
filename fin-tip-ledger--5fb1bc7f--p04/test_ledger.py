import csv
import json
import math
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from fin_model import Case, compute
from ledger import ROOT, read_json


class Physics(unittest.TestCase):
    def case(self, **changes):
        return Case.parse(read_json(ROOT/"examples/pin.json") | changes)

    def test_reference_closed_form_and_robin_tip(self):
        for ratio in [0,.25,1,4]:
            c = self.case(h_tip_W_m2K=200*ratio)
            row, profile = compute(c)
            A, P = c.section
            m = math.sqrt(c.h_side_W_m2K*P/(c.k_W_mK*A))
            b = c.h_tip_W_m2K/(c.k_W_mK*m)
            M = m*c.length_m
            expected = c.k_W_mK*A*m*70*(math.sinh(M)+b*math.cosh(M))/(math.cosh(M)+b*math.sinh(M))
            self.assertAlmostEqual(row["q_robin_W"], expected, places=12)
            for point in profile:
                s = m*(c.length_m-point["x_m"])
                ratio_T = (math.cosh(s)+b*math.sinh(s))/(math.cosh(M)+b*math.sinh(M))
                self.assertAlmostEqual(point["T_robin_K"], 300+70*ratio_T, places=11)
            tip = profile[-1]
            self.assertAlmostEqual((tip["T_fvm_K"]-300)*A*c.h_tip_W_m2K,row["q_fvm_tip_W"],places=12)
            self.assertLess(row["balance_abs_fraction"],1e-12)

    def test_direct_single_cell(self):
        c = self.case(cells=1)
        row, points = compute(c)
        a,p = c.section
        face = 2*c.k_W_mK*a/c.length_m
        terminal = 1/(1/face+1/(c.h_tip_W_m2K*a))
        mid = face*70/(face+c.h_side_W_m2K*p*c.length_m+terminal)
        self.assertAlmostEqual(300+mid,points[1]["T_fvm_K"])
        self.assertAlmostEqual(face*(70-mid),row["q_fvm_W"])

    def test_uncooled_side_heating_and_zero_reference(self):
        c = self.case(h_side_W_m2K=0, T_base_K=270)
        row,p = compute(c)
        a,_ = c.section
        q = -30/(c.length_m/(c.k_W_mK*a)+1/(c.h_tip_W_m2K*a))
        self.assertAlmostEqual(q,row["q_robin_W"],places=12)
        self.assertAlmostEqual(q,row["q_fvm_W"],places=12)
        self.assertTrue(all(abs(pt["fvm_minus_robin_K"])<1e-11 for pt in p))
        for changes in [dict(T_base_K=300),dict(h_side_W_m2K=0,h_tip_W_m2K=0)]:
            r,_ = compute(self.case(**changes))
            self.assertEqual(0,r["q_robin_W"])
            self.assertIsNone(r["err_fvm"])
            self.assertIsNone(r["balance_abs_fraction"])

    def test_long_fin_avoids_hyperbolic_overflow(self):
        c = self.case(length_m=12)
        row, profile = compute(c)
        self.assertGreater(row["mL"],1000)
        self.assertAlmostEqual(profile[-1]["T_robin_K"],300)
        self.assertTrue(math.isfinite(row["q_robin_W"]))

    def test_incompatible_geometry_field_and_types(self):
        for changes in [dict(width_m=.001), dict(diameter_m=0),dict(cells=True),
                        dict(T_air_K=-1),dict(h_tip_W_m2K=-1),dict(k_W_mK=float("nan"))]:
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.case(**changes)


class Workflow(unittest.TestCase):
    def cli(self, *args):
        return subprocess.run([sys.executable,"-B",str(ROOT/"ledger.py"),*map(str,args)],capture_output=True,text=True)

    def test_export_reopen_change_and_reject(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            out = d/"run"
            self.assertEqual(self.cli("solve",ROOT/"examples/plate.json","--out",out).returncode,0)
            self.assertEqual(self.cli("replay",out).returncode,0)
            self.assertEqual(self.cli("solve",ROOT/"examples/pin.json","--out",out).returncode,2)
            saved = read_json(out/"case.json")
            saved["h_tip_W_m2K"] = 0
            (d/"change.json").write_text(json.dumps(saved))
            self.assertEqual(self.cli("solve",d/"change.json","--out",d/"change").returncode,0)
            self.assertEqual(read_json(d/"change/summary.json")["err_adiabatic"],0)
            (out/"profile.csv").write_text("damaged")
            self.assertIn("profile.csv", self.cli("replay",out).stderr)
            (d/"bad.json").write_text('{"shape": ')
            self.assertEqual(self.cli("solve",d/"bad.json","--out",d/"bad").returncode,2)
            self.assertFalse((d/"bad").exists())

    def test_preregistered_convergence_and_counterexamples(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)/"scan"
            self.assertEqual(self.cli("sweep","--out",out).returncode,0)
            self.assertEqual(self.cli("replay",out).returncode,0)
            with (out/"models.csv").open() as f:
                models = list(csv.DictReader(f))
            with (out/"grids.csv").open() as f:
                grids = list(csv.DictReader(f))
            self.assertEqual(len(models),60)
            self.assertEqual(len(grids),240)
            for r in models:
                adr, corr = float(r["err_adiabatic"]),float(r["err_corrected"])
                if float(r["tip_to_side_h"]) == 1:
                    self.assertLess(abs(corr),abs(adr))
                if float(r["tip_to_side_h"]) == 0:
                    self.assertEqual(adr,0)
                    self.assertGreater(corr,0)
            orders = [float(r["order_previous"]) for r in grids if r["order_previous"]]
            self.assertEqual(len(orders),180)
            self.assertGreater(min(orders),1.98)
            self.assertLess(max(orders),2.01)
            self.assertLess(max(float(r["balance_abs_fraction"]) for r in grids),1e-12)


if __name__ == "__main__":
    unittest.main(verbosity=2)

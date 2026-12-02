"""Acceptance and edge tests. Read the saved experiment independently."""
import argparse
import csv
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
import numpy as np
from thermal import validate, Slab
from inverse import diagnose
from v0 import plateau, verify

ROOT = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(add_help=False)
parser.add_argument("--evidence",type=Path,default=ROOT/"evidence")
OPTIONS, rest = parser.parse_known_args()
OUT = OPTIONS.evidence.resolve()


class Acceptance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = json.loads((OUT/"config.json").read_text())

    def test_analytic_counterexample(self):
        e = verify(self.c)
        self.assertTrue(np.allclose(e["same"]["first_K"],e["same"]["second_K"]))
        self.assertGreater(abs(e["cross"]["first_K"][1]-e["cross"]["second_K"][1]),0)

    def test_solver_convergence(self):
        e = json.loads((OUT/"solver_checks.json").read_text())
        self.assertLess(e["max_balance_error_W_m2"]/self.c["flux_W_m2"],1e-8)
        self.assertLess(max(e["equilibrium_error_K"].values()),1e-7)
        for name in ("max_grid_errors_K","max_time_errors_K"):
            self.assertTrue((np.diff(e[name])<0).all())

    def test_endpoint_labels(self):
        c = dict(self.c,R_search_max=.001)
        x = c["cross_probes_m"]
        y = plateau(c,x,.00099,.008,c["flux_W_m2"])[None,:]
        fit,_,_ = diagnose(c,None,x,y,c["flux_W_m2"],"plateau","cross")
        self.assertEqual(fit["upper_kind"],"search_cap")
        self.assertIsNone(fit["width_m2K_W"])
        x = c["same_probes_m"]
        y = plateau(c,x,.004,.008,c["flux_W_m2"])[None,:]
        fit,_,_ = diagnose(c,None,x,y,c["flux_W_m2"],"plateau","same")
        self.assertEqual(fit["lower_kind"],"physical_zero")
        self.assertIsNone(fit["R_fit_m2K_W"])
        self.assertAlmostEqual(fit["R_plus_B_fit_m2K_W"],.012)

    def test_paired_observations(self):
        with (OUT/"observations.csv").open() as f:
            records = list(csv.DictReader(f))
        self.assertEqual(len(records),8*self.c["repeats"]*len(self.c["times_s"]))
        errors = {}
        for v in records:
            pair = (v["replicate"],v["index"])
            diff = np.array([float(v[f"probe{i}_K"])-float(v[f"true{i}_K"]) for i in (1,2)])
            if pair in errors:
                np.testing.assert_allclose(diff,errors[pair],atol=1e-12)
            else:
                errors[pair]=diff

    def test_reopen_export_and_reject_bad_trace(self):
        with TemporaryDirectory() as folder:
            tmp = Path(folder)
            command = [sys.executable,str(ROOT/"experiment.py"),"--config",str(OUT/"config.json"),
                       "--out",str(tmp/"fit"),"--fit"]
            bad = tmp/"bad.csv"
            bad.write_text("time_s,probe1_K,probe2_K\n1,1,2\n1,2,4\n")
            rejected = subprocess.run(command+[str(bad)],capture_output=True,text=True)
            self.assertNotEqual(rejected.returncode,0)
            self.assertIn("strictly increasing",rejected.stderr)
            accepted = subprocess.run(command+[str(OUT/"sample_trace.csv")],capture_output=True,text=True)
            self.assertEqual(accepted.returncode,0,accepted.stderr)
            fit = json.loads((tmp/"fit"/"fit.json").read_text())
            with (OUT/"fits.csv").open() as f:
                original = next(v for v in csv.DictReader(f) if v["regime"]=="design" and
                                 v["side"]=="cross" and v["stage"]=="transient" and v["replicate"]=="0")
            self.assertAlmostEqual(fit["R_fit_m2K_W"],float(original["R_fit_m2K_W"]),places=11)
            self.assertTrue((tmp/"fit"/"fit_surface.csv").is_file())

    def test_invalid_probes(self):
        for name,v in [("same_probes_m",[.004,.004]),("cross_probes_m",[.002,.003]),
                       ("sigma_K",0),("R_m2K_W",-1)]:
            with self.subTest(name=name), self.assertRaises(ValueError):
                validate(dict(self.c,**{name:v}))


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0],*rest])

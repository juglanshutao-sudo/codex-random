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
from experiment import observation_units
from review_experiment import import_fit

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
            cfg = dict(self.c)
            for key in ("R_m2K_W","B_m2K_W","weak_flux_W_m2","times_s","same_probes_m",
                        "repeats","seed","truth_cells_per_layer"):
                del cfg[key]
            (tmp/"external.json").write_text(json.dumps(cfg))
            command = [sys.executable,str(ROOT/"experiment.py"),"--config",str(tmp/"external.json"),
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

    def test_boundary_faces(self):
        c = self.c
        L, D = c["thickness_m"]
        r,b,q = c["R_m2K_W"],c["B_m2K_W"],c["flux_W_m2"]
        for n in (2,12,24):
            hot_half, cold_half = L/(2*n),D/(2*n)
            probes = [0,hot_half,L+D-cold_half,L+D,hot_half/2,L+D-cold_half/2]
            m = Slab(c,n,probes,[2.,150.,1200.])
            for boundary_b in (0,b):
                traces = m.response(r,boundary_b,q)
                be = m.backward_euler(r,boundary_b,q,2.,150.)
                hot,first,last,cold,near_hot,near_cold = np.vstack([traces,be]).T
                np.testing.assert_allclose(hot,first+q*m.half[0],atol=2e-12)
                np.testing.assert_allclose(cold,last*boundary_b/(boundary_b+m.half[-1]),atol=2e-12)
                np.testing.assert_allclose(near_hot,(first+hot)/2,atol=2e-12)
                np.testing.assert_allclose(near_cold,(last+cold)/2,atol=2e-12)
                if boundary_b == 0:
                    self.assertTrue((cold==0).all())

    def test_external_fit_independent_of_simulation(self):
        c = dict(self.c,R_search_max=.002)
        with self.assertRaisesRegex(ValueError,"simulated contact resistance"):
            validate(c)
        vals = plateau(c,c["cross_probes_m"],.0005,.003,c["flux_W_m2"])
        rows = [dict(probe1_K=vals[0],probe2_K=vals[1])]*16
        minimal = {key:c[key] for key in ("thickness_m","conductivity_W_mK","capacity_J_m3K",
                   "cross_probes_m","flux_W_m2","sigma_K","cells_per_layer","R_search_max")}
        with TemporaryDirectory() as temp:
            versions = [import_fit(cfg,rows,Path(temp)/str(i)) for i,cfg in enumerate(
                        [c,dict(c,R_m2K_W=.0001),minimal])]
        self.assertEqual(versions[0],versions[1])
        self.assertEqual(versions[1],versions[2])
        self.assertAlmostEqual(versions[0]["R_fit_m2K_W"],.0005)
        self.assertAlmostEqual(versions[0]["B_fit_m2K_W"],.003)

    def test_independent_plateau_units(self):
        c = self.c
        q = c["flux_W_m2"]
        x = c["cross_probes_m"]
        a,b = plateau(c,x,c["R_m2K_W"],c["B_m2K_W"],q)
        reading = dict(probe1_K=a+.08,probe2_K=b-.08,unit_id="first")
        def fit(rows):
            values,meta = observation_units(rows,"plateau")
            res,_,_ = diagnose(c,None,x,values,q,"plateau","cross")
            return res["width_m2K_W"],meta
        w1,meta = fit([reading]*2)
        w16,_ = fit([reading]*16)
        self.assertEqual(meta["independent_units"],1)
        plain = {k:v for k,v in reading.items() if k != "unit_id"}
        assumed = observation_units([plain]*16,"plateau")[1]
        self.assertIn("repeated_pairs_note",assumed)
        self.assertEqual(assumed["independent_units"],16)
        self.assertAlmostEqual(w1,w16,places=10)
        expected = 2*1.95996398454*c["sigma_K"]*np.sqrt(2)/q
        self.assertAlmostEqual(w16,expected,places=10)
        second = dict(reading,unit_id="second",probe1_K=a)
        many,meta = fit([reading]*16+[second])
        self.assertEqual([v["rows"] for v in meta["groups"]],[16,1])
        self.assertAlmostEqual(many,w1/np.sqrt(2),places=10)
        single_each,_ = fit([reading,second])
        self.assertAlmostEqual(many,single_each,places=11)
        for stage,rows in [("transient",[reading]),("plateau",[dict(reading,unit_id=" ")])]:
            with self.assertRaises(ValueError):
                observation_units(rows,stage)

    def test_invalid_probes(self):
        for name,v in [("same_probes_m",[.004,.004]),("cross_probes_m",[.002,.003]),
                       ("sigma_K",0),("R_m2K_W",-1)]:
            with self.subTest(name=name), self.assertRaises(ValueError):
                validate(dict(self.c,**{name:v}))


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0],*rest])

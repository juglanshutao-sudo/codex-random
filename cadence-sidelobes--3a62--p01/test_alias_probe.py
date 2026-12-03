import csv
import json
import subprocess
import sys
import unittest

import numpy as np

import alias_probe as ap
from test_cadence import ROOT


class PhaseSensitivity(unittest.TestCase):
    def test_all_phases_against_direct_regression(self):
        t, _ = ap.modified_schedule(12)
        for a,b in [(0.1,0.3),(0.3,0.1),(0.2,0.4)]:
            summary, r2 = ap.diagnose(t,a,b)
            x = np.column_stack([np.ones(len(t)),np.cos(2*np.pi*b*t),np.sin(2*np.pi*b*t)])
            y = np.cos(2*np.pi*a*t[:,None]+ap.PHASE)
            residual = y-x@np.linalg.lstsq(x,y,rcond=None)[0]
            oracle = 1-np.var(residual,axis=0)/np.var(y,axis=0)
            np.testing.assert_allclose(r2,oracle,atol=5e-13)
            self.assertGreaterEqual(r2.min()+1e-12,summary["min_r2_all"])
            self.assertLessEqual(r2.max()-1e-12,summary["max_r2_all"])

    def test_analytic_extrema_against_dense_phase_scan(self):
        t,_ = ap.modified_schedule(4)
        summary,_ = ap.diagnose(t,.1,.3)
        phi = 2*np.pi*np.arange(2000)/2000
        y = np.cos(2*np.pi*t[:,None]*.1+phi)
        x = np.column_stack([np.ones(len(t)),np.cos(2*np.pi*.3*t),np.sin(2*np.pi*.3*t)])
        residual = y - x@np.linalg.lstsq(x,y,rcond=None)[0]
        r2 = 1 - np.var(residual,axis=0)/np.var(y,axis=0)
        self.assertAlmostEqual(r2.min(),summary["min_r2_all"],places=5)
        self.assertAlmostEqual(r2.max(),summary["max_r2_all"],places=5)

    def test_exact_alias_reappears_after_omission(self):
        base,_ = ap.modified_schedule(0)
        t,changed = ap.modified_schedule(1)
        np.testing.assert_array_equal(np.flatnonzero(t-base),changed)
        summary,_ = ap.diagnose(t,.1,.3)
        self.assertEqual(summary["phases_r2_ge_099"],14)
        summary,_ = ap.diagnose(np.delete(t,changed),.1,.3)
        self.assertAlmostEqual(summary["min_r2_all"],1)
        self.assertEqual(summary["phases_r2_ge_099"],72)
        singular,_ = ap.diagnose(np.delete(t,changed),.2,.4)
        self.assertEqual((singular["source_rank"],singular["alias_rank"]),(1,1))

    def test_flat_source_is_undefined_and_reported(self):
        times = np.arange(0,100,5)
        summary, r2 = ap.diagnose(times,.2,.3)
        self.assertEqual(summary["source_rank"],0)
        self.assertIsNone(summary["min_r2_all"])
        self.assertEqual(summary["phases_defined"],0)
        self.assertTrue(np.isnan(r2).all())

    def test_raw_counts_and_cli_validation(self):
        records = list(csv.DictReader((ROOT/"alias-demo/phases.csv").read_text().splitlines()))
        self.assertEqual(len(records),2016)
        summaries = list(csv.DictReader((ROOT/"alias-demo/summary.csv").read_text().splitlines()))
        for s in summaries:
            columns = ("flipped_pairs","condition","true_freq","alias_freq")
            rows = [r for r in records if all(r[k]==s[k] for k in columns)]
            self.assertEqual(len(rows),72)
            hits = sum(float(r["alias_r2"]) >= .99-1e-12 for r in rows if r["alias_r2"])
            self.assertEqual(hits,int(s["phases_r2_ge_099"]))
        cmd = [sys.executable,"-B",str(ROOT/"alias_probe.py"),"inspect",str(ROOT/"example-gaps.json")]
        normal = subprocess.run(cmd+[".1",".3"],capture_output=True,text=True,check=True)
        self.assertEqual(json.loads(normal.stdout)["observations"],97)
        for args in ([".1",".1"],[".101",".3"],[".1",".3","--drop","97"]):
            proc = subprocess.run(cmd+args,capture_output=True,text=True)
            self.assertEqual(proc.returncode,2)
            self.assertNotIn("Traceback",proc.stderr)

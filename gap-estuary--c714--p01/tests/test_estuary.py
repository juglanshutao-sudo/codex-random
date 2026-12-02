import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

import estuary as e


class CalendarTests(unittest.TestCase):
    def test_all_grid_powers_match_direct_floating_mean_lstsq(self):
        t = np.array([0,.19,1.8,3.5,7,9.1,13.62,20.3,26.2,32.])
        y = 100+np.cos(2*np.pi*.731*t)+.4*np.sin(2*np.pi*.19*t)
        expected = []
        for f in e.GRID:
            angle = 2*np.pi*f*t
            x = np.column_stack((np.ones(len(t)),np.sin(angle),np.cos(angle)))
            residual = y-x @ np.linalg.lstsq(x,y,rcond=1e-12)[0]
            expected.append(1-residual @ residual / np.sum((y-y.mean())**2))
        np.testing.assert_allclose(e.powers(e.projector(t),y),expected,rtol=0,atol=1e-12)

    def test_translated_gappy_lattice_reflection_and_nyquist_rank(self):
        t = np.arange(33.)[::3]+.21
        y = 2+np.cos(2*np.pi*.73*t)
        p = e.powers(e.projector(t),y)
        np.testing.assert_allclose(p,p[::-1],atol=1e-12)
        self.assertEqual(e.classify(p,.73,np.ptp(t))["outcome"],"ambiguous")
        self.assertAlmostEqual(e.window(t,1),1)
        # At f=1/2 there are two parity groups whose modeled values are their group means.
        groups = np.arange(len(t)) % 2
        fitted = np.array([y[groups==g].mean() for g in groups])
        parity_power = 1-np.var(y-fitted)/np.var(y)
        self.assertAlmostEqual(p[160],parity_power)

    def test_paired_transforms(self):
        phase, err, offsets = e.random_inputs(714,13,33)
        for delta in (0,.005,.25):
            t = np.arange(33.)+delta*offsets
            y = e.simulation(t,.73,.45,phase,err)
            self.assertEqual((t[0],t[-1]),(0.,32.))
            np.testing.assert_allclose(y-3-np.sin(2*np.pi*.73*t+phase),.45*err)

    def test_cli_reopens_observations(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            cmd = [sys.executable,"estuary.py","case","--trial","8","--sigma","1.2"]
            subprocess.run(cmd+["--out",str(base/"first")],check=True,capture_output=True)
            tsv = base/"first/observations.csv"
            result = subprocess.run(cmd+["--calendar",str(tsv),"--out",str(base/"again")],
                                    check=True,capture_output=True)
            self.assertEqual(json.loads(result.stdout)["outcome"],"reflection")
            self.assertEqual(tsv.read_bytes(),(base/"again/observations.csv").read_bytes())
            with (base/"again/periodogram.csv").open() as stream:
                self.assertEqual(len(list(csv.DictReader(stream))),321)

    def test_cli_rejects_duplicate_days(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            path = base/"bad.csv"
            path.write_text("day\n0\n1\n1\n3\n32\n")
            result = subprocess.run([sys.executable,"estuary.py","case","--calendar",str(path),
                                     "--out",str(base/"out")],capture_output=True)
            self.assertEqual(result.returncode,2)
            self.assertIn(b"strictly increasing",result.stderr)
            self.assertFalse((base/"out").exists())


if __name__ == "__main__":
    unittest.main()

"""Regression cases drawn from the three independent V1 reviews."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from torsion import series_J

ROOT = Path(__file__).resolve().parent


class Selection(unittest.TestCase):
    def setUp(self):
        self.folder = Path(tempfile.mkdtemp(dir=ROOT, prefix="selection-check-"))
        self.addCleanup(shutil.rmtree,self.folder)

    def run_cli(self, *args, ok=True):
        run = subprocess.run([sys.executable,str(ROOT/"cli.py"), *map(str,args)],
                             capture_output=True,text=True)
        self.assertEqual(run.returncode,0 if ok else 2,run.stderr)

    def solve(self, example, *args):
        self.run_cli("solve",ROOT/"examples"/example,"--out",self.folder,*args)
        return json.loads((self.folder/"selection.json").read_text())

    def sweep(self, *args):
        self.run_cli("sweep","--out",self.folder,*args)
        return json.loads((self.folder/"tolerance.json").read_text())

    def test_reviewer_12_8_and_no_load(self):
        choices = self.solve("split-decision.json")["methods"]["thin_strip"]
        self.assertEqual(choices["J"]["status"],"outside")
        self.assertEqual(choices["twist"]["status"],"within")
        self.assertAlmostEqual(choices["J"]["signed_error"],0.05178815,places=7)
        self.assertAlmostEqual(choices["twist"]["signed_error"],-0.04923819,places=7)
        unloaded = self.solve("unloaded.json")["methods"]["thin_strip"]
        self.assertEqual(unloaded["twist"],{"signed_error":None,"status":"undefined_zero_torque"})
        self.assertEqual(unloaded["J"],choices["J"])

    def test_independent_boundaries(self):
        study = self.sweep()
        for metric, expected in [("J",13.235226402),("twist",12.604977526)]:
            spans = study["methods"]["thin_strip"][metric]["crossings"]
            self.assertEqual(len(spans),1)
            left,right = spans[0]["bracket"]
            self.assertLessEqual(right-left,1e-7)
            self.assertLess(abs((left+right)/2-expected),1e-7)
            for r,passes in [(left,False),(right,True)]:
                ref = series_J(r,1,1024)[0]
                signed = r/3/ref-1 if metric=="J" else ref/(r/3)-1
                self.assertEqual(abs(signed)<=0.05,passes)
        none = self.sweep("--torque-nm","0")
        self.assertEqual(none["methods"]["thin_strip"]["twist"]["status"],"undefined_zero_torque")

    def test_user_tolerance_and_reopen(self):
        choices = self.solve("split-decision.json","--tolerance-pct","6")
        self.assertEqual(choices["methods"]["thin_strip"]["J"]["status"],"within")
        self.run_cli("solve",self.folder/"case.json","--out",self.folder/"again","--tolerance-pct","6")
        self.assertEqual(choices,json.loads((self.folder/"again/selection.json").read_text()))
        self.run_cli("sweep","--out",self.folder,"--tolerance-pct","nan",ok=False)


if __name__ == "__main__":
    unittest.main(verbosity=2)

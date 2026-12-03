import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import numpy as np
from abel import peak_diagnosis

ROOT = Path(__file__).resolve().parents[1]


class DiagnosisTests(unittest.TestCase):
    def test_threshold_and_explicit_failure_modes(self):
        cases = [
            ([0,1,.8,1,0], (1,3), 'resolved'),
            ([0,1,.81,1,0], (1,3), 'shallow_valley'),
            ([1,1,1,1,1], (1,3), 'no_window_peak'),
            ([0,0,1,0,0], (1,3), 'one_window_peak'),
            ([-4,-1,-3,-2,-4], (1,3), 'nonpositive_lower_peak'),
            ([0,1,0,1,0,0,0,0,0], (2,7), 'empty_candidate_window')]
        for x,candidates,reason in cases:
            with self.subTest(reason=reason):
                self.assertEqual(peak_diagnosis(np.array(x), candidates)['reason'], reason)
        m = peak_diagnosis([0,1,0,1,0],[1,3],min_gap=3)
        self.assertEqual(m['reason'],'insufficient_peak_separation')

    def test_export_reload_and_known_counterexample(self):
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d)
            proj, profile = folder/'obs.csv', folder/'x.csv'
            def cli(*args, check=True):
                return subprocess.run([sys.executable,str(ROOT/'rim.py'),*map(str,args)],
                                      capture_output=True,text=True,check=check)
            cli('synth',proj,'--seed',1)
            cli('invert',proj,profile,'--lambda',1)
            report = json.loads(cli('diagnose',profile,14,18).stdout)
            self.assertEqual(report['reason'],'shallow_valley')
            self.assertEqual(report['pair'],[15,17])
            self.assertEqual(report['valley_index'],16)
            self.assertAlmostEqual(report['valley_drop_fraction'], .0020306293144)
            with profile.open() as f:
                density = [float(r['density']) for r in csv.DictReader(f)]
            self.assertEqual(report['valley_value'],density[16])
            for targets in [(14,14),(-1,18),(18,14),(14,32)]:
                self.assertEqual(cli('diagnose',profile,*targets,check=False).returncode,2)
            proj.write_text('existing output')
            self.assertEqual(cli('synth',proj,'--width',.0009,check=False).returncode,2)
            self.assertEqual(proj.read_text(),'existing output')

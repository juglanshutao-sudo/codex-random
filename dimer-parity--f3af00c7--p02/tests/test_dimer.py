import csv
from fractions import Fraction
from itertools import permutations
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from dimer import deposit, geometry, path_expectations, sample
from history.v0.kernel import exhaustive

ROOT = Path(__file__).resolve().parents[1]


class DimerTests(unittest.TestCase):
    def test_exhaustive_paths(self):
        table = path_expectations(8)
        for n in range(9):
            self.assertEqual(table[n], exhaustive(n))
        self.assertEqual(table[4], Fraction(10, 3))

    def test_closing_edge_acceptance(self):
        self.assertEqual(deposit([0,-1,0], [0,1,2]), [1,-1,1])

    def test_small_rings_every_order(self):
        for gaps in ([4],[0,3],[1,2],[2,2]):
            start = geometry(gaps)
            counts = []
            for order in permutations(range(len(start))):
                end = deposit(start, order)
                self.assertEqual([x==-1 for x in start], [x==-1 for x in end])
                self.assertFalse(any(end[i-1]==end[i]==0 for i in range(len(end))))
                counts.append(end.count(1))
            self.assertEqual(Fraction(sum(counts),len(counts)), sum(exhaustive(n) for n in gaps))
            self.assertEqual(max(counts),sum(n-n%2 for n in gaps))

    def test_reordered_gaps(self):
        a = sample('one',[4,2,0,5],[31],20,[])
        b = sample('two',[0,2,5,4],[81],20,[])
        for key in ['free_sites','total_sites','capacity_sites','exact_sites','exact_free_pct']:
            self.assertEqual(a[key], b[key])

    def test_study_output(self):
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp)/'data'
            cmd = [sys.executable, '-B', str(ROOT/'dimer.py'), 'study', '--out',str(out)]
            run = subprocess.run(cmd, check=True, capture_output=True, text=True)
            self.assertEqual(run.stdout, (out/'report.md').read_text())
            with (out/'trials.csv').open() as data:
                rows=list(csv.DictReader(data))
            self.assertEqual(len(rows),4800)
            summary=json.loads((out/'summary.json').read_text())
            self.assertEqual([x['exact_difference_pp'] for x in summary['contrasts']],['25/3','20/27'])
            self.assertEqual([x['threshold_5pp_met'] for x in summary['contrasts']],[True,False])
            for layout in summary['layouts']:
                values=[int(r['occupied_sites']) for r in rows if r['layout']==layout['label']]
                self.assertEqual(len(values),1200)
                self.assertAlmostEqual(sum(values)/len(values),layout['observed_sites'])
                self.assertTrue(layout['mc_four_se_check'])
            self.assertEqual(run.stdout,(ROOT/'examples/registered/report.md').read_text())
            self.assertEqual((out/'trials.csv').read_bytes(),(ROOT/'examples/registered/trials.csv').read_bytes())
            self.assertNotEqual(subprocess.run(cmd,capture_output=True).returncode,0)

    def test_invalid_and_recovery(self):
        for args in (['study','--blocks','3'], ['study','--means','5'], ['layout','--gaps','0,0'],
                     ['layout','--gaps','-1'], ['study','--reps','1'], ['study','--seeds','2,2']):
            result=subprocess.run([sys.executable,'-B',str(ROOT/'dimer.py'),*args],capture_output=True,text=True)
            self.assertEqual(result.returncode,2)
            self.assertNotIn('Traceback',result.stderr)
        result=subprocess.run([sys.executable,'-B',str(ROOT/'dimer.py'),'layout','--gaps','0,1','--reps','2'],
                              check=True,capture_output=True,text=True)
        self.assertIn('0.000%', result.stdout)

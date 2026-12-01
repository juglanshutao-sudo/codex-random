import csv
import io
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
SVG = '{http://www.w3.org/2000/svg}'


class Workflow(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.cwd = Path(self.temp.name)

    def cli(self, *args, code=0):
        run = subprocess.run([sys.executable, str(ROOT / 'stopstrip.py'), *args],
                             capture_output=True, text=True, cwd=self.cwd)
        self.assertEqual(run.returncode, code, run.stderr)
        self.assertNotIn('Traceback', run.stderr)
        return run

    def plan(self, *options):
        return self.cli('plan', '--base', '2', '--step', '1', '--bands', '4',
                        '--out', 'p.json', *options)

    def journal(self, records):
        (self.cwd / 'run.csv').write_text('seconds,covered_left\n' + records)

    def audit(self):
        result = self.cli('audit', 'p.json', 'run.csv', '--csv')
        return list(csv.DictReader(io.StringIO(result.stdout)))

    def test_ilford_replay_from_disk(self):
        self.plan()
        self.journal('2,0\n2,1\n4,2\n8,3\n')
        rows = self.audit()
        self.assertEqual([float(r['actual_s']) for r in rows], [2,4,8,16])
        self.assertEqual([float(r['delta_s']) for r in rows], [0]*4)

    def test_bound_journal_matches_paper_and_rejects_another_plan(self):
        self.plan()
        self.cli('journal', 'p.json', '--out', 'bound.csv')
        log = self.cwd/'bound.csv'
        token = log.read_text().splitlines()[0].split(',')[1]
        self.cli('card','p.json','--out','card.svg')
        self.assertIn(token,(self.cwd/'card.svg').read_text())
        log.write_text(log.read_text() + '2,0\n')
        self.cli('audit', 'p.json', 'bound.csv', '--csv')
        self.plan('--bands','7','--out','other.json')
        self.assertIn('plan ID mismatch',self.cli('audit','other.json','bound.csv',code=2).stderr)

    def test_legacy_journal_indicates_unconfirmed_plan(self):
        self.plan()
        self.journal('2,0\n')
        result = self.cli('audit','p.json','run.csv','--csv')
        self.assertIn('unconfirmed',result.stderr)
        self.assertEqual(len(list(csv.DictReader(io.StringIO(result.stdout)))),4)

    def test_wrong_order_and_extra_burst(self):
        self.plan()
        self.journal('2,0\n2,3\n4,2\n8,1\n0.125,2\n')
        rows = self.audit()
        self.assertEqual([float(r['actual_s']) for r in rows], [2,10,14.125,16.125])
        self.assertEqual([float(r['delta_s']) for r in rows], [0,6,6.125,.125])

    def test_early_stop_and_fully_covered_burst(self):
        self.plan()
        self.journal('1.5,0\n9,4\n')
        self.assertEqual([float(r['actual_s']) for r in self.audit()], [1.5]*4)

    def test_card_quantized_thirds_and_spatial_masks(self):
        self.plan('--base','8','--step','1/3','--tick','0.1')
        self.cli('card','p.json','--out','card.svg')
        svg = ET.parse(self.cwd / 'card.svg').getroot()
        self.assertEqual((svg.get('width'), svg.get('height')), ('210mm','297mm'))
        rows = svg.findall(".//" + SVG + "g[@class='exposure']")
        self.assertEqual([float(r.get('data-seconds')) for r in rows], [8,2.1,2.6,3.3])
        self.assertEqual([float(r.get('data-total')) for r in rows], [8,10.1,12.7,16])
        for i,row in enumerate(rows):
            self.assertEqual([box.get('data-state') for box in row.findall(SVG+'rect')
                              if box.get('data-state')], ['covered']*i+['open']*(4-i))
        self.assertIn('2.6', self.cli('sheet','p.json').stdout)

    def test_bad_plan_and_quantization_collision(self):
        for base in ['0','NaN','-5','Infinity','1e9999']:
            with self.subTest(base=base):
                self.assertTrue(self.cli('plan','--base',base,'--out','p.json',code=2).stderr)
        error = self.cli('plan','--base','1','--step','1/12','--tick','1','--out','p.json',code=2)
        self.assertIn('tick', error.stderr)
        self.assertFalse((self.cwd/'p.json').exists())
        (self.cwd/'p.json').write_text('{"version":true}')
        self.cli('sheet','p.json',code=2)

    def test_invalid_journal_diagnostic(self):
        self.plan()
        for line in ['2,5','2,-1','0,0','NaN,0','2,1.5','3,,4','1e9999,0']:
            with self.subTest(line=line):
                self.journal(line+'\n')
                self.assertIn('line 2', self.cli('audit','p.json','run.csv',code=2).stderr)

    def test_overwrite_guard(self):
        self.plan()
        f = self.cwd/'p.json'
        before = f.read_bytes()
        self.cli('plan','--base','12','--out','p.json',code=2)
        self.assertEqual(before, f.read_bytes())

    def test_rounding_drift(self):
        self.plan('--base','8','--step','1/3','--bands','7','--tick','1')
        self.cli('card','p.json','--out','card.svg')
        rows = ET.parse(self.cwd/'card.svg').findall(".//" + SVG + "g[@class='exposure']")
        self.assertEqual([int(r.get('data-seconds')) for r in rows], [8,2,3,3,4,5,7])

if __name__ == '__main__':
    unittest.main()

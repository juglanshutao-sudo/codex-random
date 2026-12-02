"""Regression oracle; no dependencies. Run with python3 verify.py."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from fractions import Fraction as R
from xml.etree import ElementTree as ET
from fieldcard import classify, fields_for

ROOT = Path(__file__).resolve().parent

def cli(mode, path, *args):
    return subprocess.run([sys.executable,str(ROOT/'fieldcard.py'),mode,str(path),*args],
                          cwd=ROOT,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'},
                          text=True,capture_output=True)

class Verification(unittest.TestCase):
    def test_field_interiors_and_crossings(self):
        # Independent oracle ordered from A pole to P pole, per BGS Figure 12.
        reference = [
            (2, ['6','7','8','9','10']), (15,['6*','7*','8*','9*','10*']),
            (40,['2','3a','3b','4','5']), (75,['1b']*5), (95,['1a']*5)]
        for q,ids in reference:
            for a,expected in zip((96,80,50,20,4),ids):
                self.assertEqual(fields_for(R(q), R(a)),[expected])
        for k,q in enumerate((5,20,60,90)):
            for j,r in enumerate((90,65,35,10)):
                expected = set(reference[k][1][j:j+2] + reference[k+1][1][j:j+2])
                self.assertEqual(set(fields_for(R(q),R(r))),expected)
        self.assertEqual(fields_for(R(100),None),['1a'])

    def test_real_samples_and_artifacts(self):
        expected = ['monzogranite']*4+['syenogranite']*2
        with tempfile.TemporaryDirectory() as folder:
            svg = Path(folder)/'chart.svg'
            run = cli('modal','examples/chelmsford.csv','--svg',str(svg))
            self.assertEqual(run.returncode,0,run.stderr)
            data = json.loads(run.stdout)
            self.assertEqual([r['names'][0] for r in data['samples']],expected)
            self.assertEqual(ET.parse(svg).getroot().tag,'{http://www.w3.org/2000/svg}svg')
            self.assertEqual(run.stdout,(ROOT/'demo/chelmsford.json').read_text())
            self.assertEqual(svg.read_bytes(),(ROOT/'demo/chelmsford.svg').read_bytes())
        for card in data['samples']:
            self.assertEqual(sum(map(R,card['QAP_percent_exact'].values())),100)
        self.assertEqual(data['samples'][0]['QAP_percent_exact']['Q'],'14400/467')

    def test_counts_mixed_rows(self):
        run = cli('counts','examples/edges.csv')
        self.assertEqual(run.returncode,1)
        records = {r['sample_id']:r for r in json.loads(run.stdout)['samples']}
        self.assertEqual(set(records['junction']['fields']),{'3a','3b','7*','8*'})
        self.assertEqual(records['junction']['fields'],records['junction-scaled']['fields'])
        self.assertEqual(records['apex']['barycentric_xy'],[0.5,0.866025404])
        self.assertEqual(records['ninety-M']['reason'],'M_ge_90')
        self.assertEqual(records['F-and-Q']['reason'],'Q_and_F')
        self.assertEqual(records['F-only']['reason'],'F_present')
        self.assertEqual(records['needs-An']['names'],['monzodiorite','monzogabbro'])
        self.assertEqual(records['after-errors']['fields'],['3b'])
        self.assertEqual(records['zero-total']['status'],'invalid')

    def test_reported_precision(self):
        run = cli('modal','examples/modal-limits.csv')
        self.assertEqual(run.returncode,1)
        rows = json.loads(run.stdout)['samples']
        self.assertEqual([c['status'] for c in rows],['boundary','needs_review','invalid','invalid','field'])
        self.assertEqual(rows[1]['raw']['trace_limit'],'0.1')
        self.assertEqual(rows[1]['raw']['Q'],'tr')
        self.assertEqual(rows[0]['raw']['Q'],'20.0')

    def test_pole_and_scale(self):
        for factor in (1,19,1221):
            raw = dict(zip(('Q','A','P','M','F'),map(str,[factor*12,factor*33,factor*55,factor*17,0])))
            card = classify({'sample_id':'S',**raw},'counts')
            self.assertEqual(card['fields'],['8*'])
        self.assertEqual(fields_for(R(0),R(100)),['6'])
        self.assertEqual(fields_for(R(0),R(0)),['10'])

    def test_batch_schema_duplicate_and_output_collision(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'a.csv'
            path.write_text('Q,A\n1,2\n')
            self.assertEqual(cli('counts',path).returncode,2)
            path.write_text('sample_id,Q,A,P,M,F\na,20,50,30,0,0\na,20,50,30,0,0\nb,1\nc,3,4,5,0,0\n')
            original = path.read_bytes()
            self.assertEqual(cli('counts',path,'--json',str(path)).returncode,2)
            self.assertEqual(path.read_bytes(),original)
            run = cli('counts',path)
            self.assertEqual(run.returncode,1)
            self.assertEqual([c['status'] for c in json.loads(run.stdout)['samples']],
                             ['boundary','invalid','invalid','field'])

if __name__ == '__main__':
    unittest.main(verbosity=2)

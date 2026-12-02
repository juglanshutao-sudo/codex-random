import csv
import io
import itertools
import json
from pathlib import Path
import subprocess
import sys
import unittest
from fractions import Fraction as F
import stackscope as s

MODEL = Path(__file__).parent / 'examples' / 'carriage.json'


class StackTests(unittest.TestCase):
    def setUp(self):
        self.model = s.read_model(MODEL)

    def test_corners_and_witnesses(self):
        a = s.analytic(self.model)
        rows = self.model.parts
        corners = [self.model.offset + sum(p.c*x for p,x in zip(rows, xs))
                   for xs in itertools.product(*[(p.lo,p.hi) for p in rows])]
        for side, target in [('low',min(corners)),('high',max(corners))]:
            bound = a['bounds'][side]
            self.assertEqual(F(bound['value']), target)
            self.assertEqual(sum(p.c*F(bound['witness'][p.name]) for p in rows), target)
        self.assertEqual((min(corners), max(corners)), (F('-.04'), F('.42')))

    def test_moments_and_ranking(self):
        a = s.analytic(self.model)
        self.assertEqual(F(a['analytic_mean']), F(24)+F('.02')-(F(20)+F('.04')/3)-2*F('1.91'))
        expected = F('.2')**2/12 + (F('.1')**2+F('.06')**2-F('.1')*F('.06'))/18+2*F('.08')**2/12
        self.assertEqual(F(a['analytic_variance']), expected)
        self.assertEqual(a['sensitivity'][0]['name'], '槽宽')
        self.assertAlmostEqual(sum(r['variance_share'] for r in a['sensitivity']), 1)

    def test_sampling_replays_and_converges(self):
        first = s.analyze(self.model, 12000, 29)
        self.assertEqual(first,s.analyze(self.model,12000,29))
        self.assertNotEqual(first['simulation'],s.analyze(self.model,12000,30)['simulation'])
        sim = first['simulation']
        self.assertLess(abs(sim['mean']-float(F(first['analytic_mean']))),5*sim['mean_standard_error'])
        self.assertEqual(sim['checkpoints'][-1]['accepted'],sim['accepted'])
        self.assertGreater(sim['yield_wilson95'][1],sim['yield'])

    def test_reject_invalid_deviations_and_modes(self):
        spec = json.loads(MODEL.read_text())
        for change in [{'mode_deviation': .5}, {'plus': -.1}, {'distribution':'normal'}]:
            broken = json.loads(json.dumps(spec))
            broken['components'][1].update(change)
            with self.assertRaises(ValueError):
                s.parse_model(broken)

    def test_fixed_chain_on_acceptance_limit(self):
        raw = json.loads(MODEL.read_text())
        for p in raw['components']:
            p.update(minus=0, plus=0)
            p.pop('mode_deviation', None)
        raw['acceptance'] = ['.2','.2']
        result=s.analyze(s.parse_model(raw), 11, 4)
        self.assertEqual(result['simulation']['accepted'],11)
        self.assertEqual(result['analytic_variance'],'0')

    def test_offset_zones_and_fixed_deviation(self):
        spec = {'name':'Offset fit','unit':'mm','acceptance':['3.91','4.13'],
                'components':[
                    {'name':'ledge','nominal':10,'lower_deviation':'.02','upper_deviation':'.06',
                     'coefficient':1,'distribution':'triangular'},
                    {'name':'shoe','nominal':3,'minus':'-.03','plus':'-.01',
                     'coefficient':-2,'distribution':'uniform'},
                    {'name':'datum','nominal':0,'minus':'.01','plus':'.01',
                     'coefficient':1,'distribution':'triangular'}]}
        model = s.parse_model(spec)
        self.assertEqual(model.parts[0].mode, F('10.04'))
        self.assertEqual(model.parts[2].mode, F('.01'))
        result=s.analyze(model,500,832)
        self.assertEqual(result['bounds']['low']['value'],'4.05')
        self.assertEqual(result['bounds']['high']['value'],'4.13')
        self.assertEqual(F(result['analytic_mean']),F('4.09'))
        self.assertEqual(result['simulation']['accepted'],500)
        for bad in [{'minus':'.02'}, {'upper_deviation':'.01'}, {'mode_deviation':0}]:
            item=spec['components'][0]
            original=item.copy()
            item.update(bad)
            with self.assertRaises(ValueError):
                s.parse_model(spec)
            item.clear()
            item.update(original)

    def test_cli_csv(self):
        run=subprocess.run([sys.executable,'-B',str(MODEL.parents[1]/'stackscope.py'),str(MODEL),
                            '--samples','250','--format','csv'],capture_output=True,text=True,check=True)
        self.assertEqual(list(csv.DictReader(io.StringIO(run.stdout)))[0]['name'],'槽宽')


if __name__=='__main__':
    unittest.main()

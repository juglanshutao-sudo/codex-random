import csv
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from tint import observations
from tones import check_rows, compress, fit, inverse, predict, project

ROOT = Path(__file__).resolve().parents[1]


class Calibration(unittest.TestCase):
    def test_reversal_and_plateau(self):
        rows = [dict(group='a',patch=str(k),k=k,lstar=y)
                for k,y in zip((0,25,50,75,100),(95,70,47,49,12))]
        curve = project(rows)
        for (_, value), expected in zip(curve, (95,70,48,48,12)):
            self.assertAlmostEqual(value,expected)
        self.assertEqual(inverse(curve,curve[2][1]),dict(status='plateau',k_low=50,k_high=75,k_mid=62.5))
        self.assertEqual(inverse(curve,99)['status'],'unreachable')

    def test_unequal_number_of_repeats(self):
        a = [dict(group='a', patch=str(i), k=i%2*100, lstar=90-i%2*80) for i in range(20)]
        b = [dict(group='b', patch=str(i), k=i*100, lstar=100-i*80) for i in range(2)]
        self.assertAlmostEqual(project(a+b)[0][1],95)
        self.assertAlmostEqual(project(a+b)[1][1],15)

    def test_sparse_support(self):
        curve = [(12,90),(65,44)]
        self.assertAlmostEqual(inverse(curve,predict(curve,30))['k_mid'],30)
        with self.assertRaisesRegex(ValueError,'support'):
            predict(curve,0)

    def test_full_flat_inverse(self):
        self.assertEqual(inverse([(5,50),(20,50),(90,50)],50)['k_high'],90)

    def test_csv_checks(self):
        row = dict(group='sheet',patch='p',k=0,lstar=90)
        for bad in ('nan','90x','-1','101',False):
            with self.assertRaises(ValueError): check_rows([{**row,'lstar':bad}])
        with self.assertRaisesRegex(ValueError,'duplicate'): check_rows([row,row])

    def test_group_folds(self):
        model = fit(observations(ROOT/'data/train.csv'))
        self.assertEqual(len(model['cv']['folds']),30)
        self.assertEqual(model['selected_limit'],5)
        for fold in model['cv']['folds']:
            self.assertEqual(fold['patches'],21)

    def test_cli_workflow(self):
        def run(*args):
            return subprocess.run([sys.executable,'-B',str(ROOT/'tint.py'),*map(str,args)],
                                  capture_output=True,text=True)
        with tempfile.TemporaryDirectory() as tmp:
            old, new = Path(tmp)/'old.json', Path(tmp)/'new.json'
            self.assertEqual(run('fit',ROOT/'data/train.csv',old).returncode,0)
            initial = old.read_bytes()
            out = run('inverse',old,'50','100')
            self.assertEqual(out.returncode,0)
            data = list(csv.DictReader(io.StringIO(out.stdout)))
            self.assertEqual([r['status'] for r in data],['unique','unreachable'])
            pred = run('predict',old,data[0]['k_mid'])
            self.assertAlmostEqual(float(next(csv.DictReader(io.StringIO(pred.stdout)))['lstar']),50)
            self.assertEqual(run('refit',old,ROOT/'data/feedback.csv',new).returncode,0)
            self.assertEqual(old.read_bytes(),initial)
            self.assertIn('reused group IDs',run('evaluate',old,ROOT/'data/train.csv').stderr)
            self.assertEqual(run('inverse',old,'nan').returncode,2)
            model = json.loads(new.read_text())
            model['curve'][0][1] -= 5
            new.write_text(json.dumps(model))
            self.assertIn('disagrees',run('predict',new,'5').stderr)


if __name__ == '__main__':
    unittest.main()

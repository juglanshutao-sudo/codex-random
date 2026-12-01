import csv
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from mileage import ROOT, SOURCE, predict, read_bundle, train


class Workflow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bundle = train(SOURCE, 554, .9)
        cls.car = json.loads((ROOT / 'examples/citroen.json').read_text())

    def test_validation_and_scope(self):
        model = self.bundle['model']
        for field, bad in [('weight', 0), ('weight', None), ('horsepower', True),
                           ('model_year', 4), ('origin', 4), ('acceleration', float('nan')),
                           ('mpg', 31), ('cylinders', 4.2)]:
            with self.subTest(field=field, bad=bad), self.assertRaises(ValueError):
                predict(model, dict(self.car, **{field: bad}))
        missing = dict(self.car)
        del missing['horsepower']
        self.assertIn('imputed', predict(model, missing)['warnings'][0])
        self.assertEqual(predict(model, dict(self.car, model_year=2025))['status'], 'abstained')
        later = predict(model, dict(self.car, model_year=1981))
        self.assertEqual(later['status'], 'estimated')
        self.assertIn('outside fit range', later['warnings'][0])

    def test_retrain_reload_export(self):
        def cli(*args):
            return subprocess.check_output([sys.executable, '-B', str(ROOT/'mileage.py'), *args], text=True)
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp)/'refit.json'
            self.assertIn('57 / 89', cli('train', '--out', target))
            self.assertEqual(read_bundle(target), self.bundle)
            self.assertIn('1974', cli('audit', target, '--by-year'))
            rows = list(csv.DictReader(io.StringIO(cli('audit', target, '--rows'))))
            self.assertEqual(len(rows), 151)
            self.assertEqual(len({r['id'] for r in rows}), 151)
            for r in rows:
                hit = float(r['lower_mpg']) <= float(r['observed_mpg']) <= float(r['upper_mpg'])
                self.assertEqual(hit, r['covered']=='True')
            answer = json.loads(cli('predict', target, ROOT/'examples/citroen.json'))
            self.assertEqual(answer, predict(self.bundle['model'], self.car))
            edit = json.loads(cli('predict', target, ROOT/'examples/weight-edit.json'))
            self.assertGreater(edit['point_mpg'], answer['point_mpg'])
            damaged = json.loads(target.read_text())
            damaged['model']['radius'] += 1
            target.write_text(json.dumps(damaged))
            with self.assertRaisesRegex(ValueError, 'radius'):
                read_bundle(target)

    def test_no_label_leakage(self):
        ids = {row['id'] for row in self.bundle['held_out']}
        file_lines = SOURCE.read_text().splitlines()
        for i in ids:
            _, rest = file_lines[i-1].split(maxsplit=1)
            file_lines[i-1] = '999.9 ' + rest
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp)/'mutated.data'
            source.write_text('\n'.join(file_lines))
            altered = train(source, 554, .9)
        self.assertEqual(altered['model'], self.bundle['model'])
        self.assertEqual(altered['calibration'], self.bundle['calibration'])
        self.assertFalse(any(r['covered'] for r in altered['held_out']))

    def test_true_unlabeled_example(self):
        first = (ROOT/'data/unlabeled-original.txt').read_text().splitlines()[0]
        fields, name = first.split('"')[:2]
        mpg, cyl, disp, hp, wt, acc, yr, origin = fields.split()
        self.assertEqual(mpg, 'NA')
        self.assertEqual(self.car, dict(car_name=name, cylinders=float(cyl), displacement=float(disp),
                         horsepower=float(hp), weight=float(wt), acceleration=float(acc),
                         model_year=1900+int(float(yr)), origin=float(origin)))

    def test_level_audit_and_signed_misses(self):
        from sensitivity import compare
        levels = list(compare(self.bundle, [.8, .9, .95]))
        self.assertEqual(len(levels), 6)
        for row in levels:
            self.assertEqual(row['hits']+row['below']+row['above'], row['n'])
        self.assertEqual([(r['hits'], r['below'], r['above']) for r in levels
                          if r['nominal']==.9], [(60, 1, 1), (57, 2, 30)])
        for partition in ('historical', 'future'):
            samples = [r for r in levels if r['partition']==partition]
            self.assertEqual([r['rank'] for r in samples], [51, 57, 60])
            self.assertEqual([r['hits'] for r in samples], sorted(r['hits'] for r in samples))

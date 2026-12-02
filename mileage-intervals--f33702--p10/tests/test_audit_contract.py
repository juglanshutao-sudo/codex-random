import copy
import csv
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from mileage import ROOT, SOURCE, predict, save, train
from support_stress import rewrite_weights


def command(*args):
    return subprocess.run([sys.executable, '-B', str(ROOT / 'mileage.py'), *args],
                          text=True, capture_output=True)


class AuditContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bundle = train(SOURCE, 554, .9)

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / 'trial.json'

    def test_inconsistent_fields_fail_for_summary_and_csv(self):
        for key, change in [('covered', lambda x: not x), ('lower_mpg', lambda x: x + .5),
                            ('upper_mpg', lambda x: x - .01), ('point_mpg', lambda x: x + 1),
                            ('serving_status', lambda x: 'abstained')]:
            with self.subTest(key=key):
                bundle = copy.deepcopy(self.bundle)
                row = bundle['held_out'][0]
                row[key] = change(row[key])
                save(self.path, bundle)
                for flags in [[], ['--rows']]:
                    res = command('audit', self.path, *flags)
                    self.assertEqual(res.returncode, 2, res.stdout)
                    self.assertIn('held-out', res.stderr)
                    self.assertFalse(res.stdout)

    def test_unsupported_custom_rows_and_mixed_denominators(self):
        # Make all future cars and one historical car 40,000 lb. Leave fit
        # and calibration sets untouched, including all targets.
        marked = {r['id'] for r in self.bundle['held_out'] if r['partition']=='future'}
        marked.add(self.bundle['held_out'][0]['id'])
        custom = self.path.with_suffix('.data')
        rewrite_weights(SOURCE, custom, marked, 40000)
        self.assertEqual(command('train', '--data', custom, '--out', self.path).returncode, 0)
        altered = json.loads(self.path.read_text())
        self.assertEqual(altered['model'], self.bundle['model'])
        self.assertEqual(altered['calibration'], self.bundle['calibration'])
        self.assertEqual(len(altered['held_out']), 151)
        export = command('audit', self.path, '--rows')
        self.assertEqual(export.returncode, 0, export.stderr)
        rows = list(csv.DictReader(io.StringIO(export.stdout)))
        self.assertEqual(len(rows), 151)
        for stored, row in zip(altered['held_out'], rows):
            served = predict(altered['model'], stored['features'])
            self.assertEqual(row['serving_status'], served['status'])
            self.assertTrue(row['lower_mpg'])
            self.assertEqual(row['served_lower_mpg'], '' if int(row['id']) in marked else row['lower_mpg'])
        summary = command('audit', self.path).stdout
        self.assertRegex(summary, r'historical.*\d+/61\s+\([\d.]+%\)\s+1\s+0')
        self.assertRegex(summary, r'future.*0/0\s+\(n/a\)\s+89\s+0')

    def test_legacy_v1_still_predicts_and_reports_unknown_eligibility(self):
        bundle = copy.deepcopy(self.bundle)
        bundle['format'] = 'mileage-intervals/v1'
        for row in bundle['held_out']:
            row.pop('features', None)
            row.pop('serving_status', None)
        save(self.path, bundle)
        result = command('audit', self.path)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertRegex(result.stdout, r'future.*0/0\s+\(n/a\)\s+0\s+89')
        self.assertEqual(command('predict', self.path, ROOT/'examples/citroen.json').returncode, 0)
        rows = list(csv.DictReader(io.StringIO(command('audit', self.path, '--rows').stdout)))
        self.assertTrue(all(r['serving_status']=='unknown' and not r['served_covered'] for r in rows))

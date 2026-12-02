import csv
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


class ReviewCases(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        tmp = Path(self.directory.name)
        self.model = tmp / 'model.json'
        patches = tmp / 'shallow.csv'
        patches.write_text('group,patch,k,lstar\nA,w,0,50\nA,b,100,49.99999999995\n'
                           'B,w,0,50\nB,b,100,49.99999999995\n')
        self.cli('fit', patches, self.model, check=True)

    def cli(self, *args, check=False):
        return subprocess.run([sys.executable, '-B', str(ROOT / 'tint.py'), *map(str,args)],
                              text=True, capture_output=True, check=check)

    def test_shallow_slope_and_outside_level(self):
        result = self.cli('inverse', self.model, '50', '49.999999999975', '50.00000000001', check=True)
        white, middle, outside = list(csv.DictReader(io.StringIO(result.stdout)))
        self.assertEqual([r['status'] for r in (white,middle,outside)], ['unique','unique','unreachable'])
        self.assertEqual(float(white['k_mid']), 0)
        self.assertAlmostEqual(float(middle['k_mid']), 50, delta=.01)
        self.assertEqual(outside['k_mid'], '')

    def test_overflowing_model_measurement(self):
        data = json.loads(self.model.read_text())
        data['observations'][0]['lstar'] = 10**400
        self.model.write_text(json.dumps(data))
        result = self.cli('predict', self.model, '10')
        self.assertEqual(result.returncode, 2)
        self.assertIn('L*', result.stderr)
        self.assertNotIn('Traceback', result.stderr)

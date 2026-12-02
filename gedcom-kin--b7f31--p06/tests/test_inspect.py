import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = b'''0 HEAD
1 GEDC
2 VERS 7.0
0 @A@ INDI
1 FAMC @absent@
1 FAMS @FD@
0 @FD@ FAM
1 HUSB @A@
0 @FD@ FAM
0 TRLR
'''


class InspectTests(unittest.TestCase):
    def show(self, subject, *options):
        p = subprocess.run([sys.executable, str(ROOT/'kin.py'), '-', '--show', subject, *options], input=DATA, capture_output=True, check=True)
        return p.stdout.decode()

    def test_unresolved_person(self):
        view = json.loads(self.show('@A@', '--json'))
        self.assertEqual({f['code'] for f in view['findings']}, {'DANGLING','AMBIGUOUS'})
        dangling = view['findings'][0]['declaration']
        self.assertEqual(dangling, dict(owner='@A@',tag='FAMC',target='@absent@',line=5))
        self.assertIn('DANGLING', self.show('@A@'))

    def test_duplicate_subject(self):
        view = json.loads(self.show('@FD@', '--json'))
        self.assertEqual([r['line'] for r in view['records']], [7,9])
        self.assertIsNone(view['record'])
        self.assertEqual({f['code'] for f in view['findings']}, {'AMBIGUOUS','DUPLICATE_ID'})
        self.assertIn('DUPLICATE_ID', self.show('@FD@'))

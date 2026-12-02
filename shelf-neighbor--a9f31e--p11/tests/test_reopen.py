import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from formats import iso_day, load_events
from model import train

ROOT = Path(__file__).resolve().parents[1]


class ReopenTests(unittest.TestCase):
    def test_corrupt_models_are_rejected_by_both_read_entry_points(self):
        events,digest = load_events(ROOT/'examples/loans.csv')
        original = train(events, iso_day('2024-01-01'), set(), digest)
        def invalid(mutator):
            data=copy.deepcopy(original)
            mutator(data)
            return json.dumps(data)
        cases = [
            '{', '[]', invalid(lambda d:d.pop('histories')),
            invalid(lambda d:d['pairs'][0].__setitem__(2,10_000)),
            invalid(lambda d:d['pairs'][0].__setitem__(2,True)),
            invalid(lambda d:d['pairs'].__setitem__(0,[*d['pairs'][0][:2][::-1],d['pairs'][0][2]])),
            invalid(lambda d:next(p for p in d['pairs'] if p[2]==2).__setitem__(2,1)),
            invalid(lambda d:d['pairs'].pop()),
            invalid(lambda d:d['pairs'].append(d['pairs'][0])),
            invalid(lambda d:d['pairs'][0].__setitem__(0,'unknown-title')),
            invalid(lambda d:d['histories']['Aster'].append(d['histories']['Aster'][0])),
            invalid(lambda d:d.update(training_events=1)),
            invalid(lambda d:d.update(source_sha256='123',cutoff='bogus')),
            invalid(lambda d:d.update(histories={}, pairs=[])),
        ]
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'model.json'
            for content in cases:
                path.write_text(content)
                for sub, key in [('recommend','Aster'),('related','Reed atlas')]:
                    with self.subTest(content=content[:60], sub=sub):
                        cp=subprocess.run([sys.executable,str(ROOT/'shelf.py'),sub,str(path),key],
                                          capture_output=True,text=True)
                        self.assertNotEqual(cp.returncode,0)
                        self.assertIn('invalid model',cp.stderr)
                        self.assertNotIn('Traceback',cp.stderr)
                        self.assertFalse(cp.stdout)

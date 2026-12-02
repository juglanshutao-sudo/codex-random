import csv
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from stockout import main

ROOT = Path(__file__).resolve().parent


class PublicationTests(unittest.TestCase):
    def run_small(self, d, seed=0):
        main(['study','--out',str(d),'--seeds','1','--train','32','--regimes','mixed',
              '--test','4','--seed-start',str(seed)])

    def test_original_failure_preserves_existing_trial(self):
        with TemporaryDirectory() as d:
            out=Path(d)
            (out/'trials.csv').write_bytes(b'prior trial data\n')
            (out/'summary.csv').mkdir()
            with self.assertRaisesRegex(ValueError, 'expected a CSV'):
                self.run_small(out)
            self.assertEqual((out/'trials.csv').read_bytes(), b'prior trial data\n')

    def test_failed_switch_preserves_earlier_complete_snapshot(self):
        with TemporaryDirectory() as d:
            out=Path(d)
            self.run_small(out)
            old=(out/'.stockout/current').resolve()
            with patch('publication.switch_current',side_effect=OSError('injected switch failure')):
                with self.assertRaises(OSError):
                    self.run_small(out,17)
            self.assertEqual((out/'.stockout/current').resolve(),old)
            for name in ('trials.csv','summary.csv'):
                self.assertEqual((out/name).read_bytes(),(old/name).read_bytes())

    def test_legacy_regular_pair_migration(self):
        with TemporaryDirectory() as d:
            out=Path(d)
            for name in ('trials.csv','summary.csv'):
                (out/name).write_bytes(name.encode())
            self.run_small(out)
            snapshots=[p for p in (out/'.stockout').iterdir() if not p.is_symlink()]
            self.assertEqual(len(snapshots),2)
            legacy=next(p for p in snapshots if (p/'trials.csv').read_bytes()==b'trials.csv')
            self.assertEqual((legacy/'summary.csv').read_bytes(), b'summary.csv')

    def test_competing_processes_commit_whole_configurations(self):
        with TemporaryDirectory() as d:
            base=[sys.executable,str(ROOT/'stockout.py'),'study','--out',d,'--test','24']
            commands=[base+['--regimes',r,'--seeds',str(i+1),'--train','12']
                      for i,r in enumerate(('mixed','open','closed','informative'))]
            procs=[subprocess.Popen(c,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True) for c in commands]
            snapshots=[]
            for proc in procs:
                stdout,stderr=proc.communicate()
                self.assertEqual(proc.returncode,0,stderr)
                snapshots.append(Path(stdout.strip().split(' in ',1)[1]))
            self.assertEqual(len(set(snapshots)),4)
            for snap in snapshots:
                meta=json.loads((snap/'run.json').read_text())
                for name,h in meta['sha256'].items():
                    self.assertEqual(sha256((snap/name).read_bytes()).hexdigest(),h)
                with (snap/'trials.csv').open() as f:
                    trials=list(csv.DictReader(f))
                with (snap/'summary.csv').open() as f:
                    summary=list(csv.DictReader(f))
                self.assertEqual(len(trials),meta['config']['seeds'])
                self.assertEqual(len(summary),1)
                self.assertEqual(summary[0]['regime'],meta['config']['regimes'][0])
                self.assertEqual({r['regime'] for r in trials},{summary[0]['regime']})
            current=(Path(d)/'.stockout/current').resolve()
            self.assertIn(current,snapshots)
            for name in ('trials.csv','summary.csv'):
                self.assertEqual((Path(d)/name).resolve(),current/name)

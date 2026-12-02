import csv
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from stockout import generate, evaluate, main

ROOT = Path(__file__).resolve().parent


class StudyTests(unittest.TestCase):
    def test_same_holdout_and_prefix(self):
        rows,h = generate(17,32,2048,'mixed')
        long,h2 = generate(17,192,2048,'mixed')
        self.assertEqual(rows, long[:32])
        self.assertEqual(h,h2)
        self.assertEqual(generate(17,32,2048,'informative')[1],h)
        self.assertNotEqual(h,generate(18,32,2048,'mixed')[1])

    def test_oracle_and_abstention(self):
        for seed in range(16):
            closed = evaluate(seed,192,2048,'closed',4,1)
            opened = evaluate(seed,192,2048,'open',4,1)
            self.assertEqual(closed['oracle_q'],8)
            self.assertIsNone(closed['km_q'])
            self.assertEqual(closed['paired_total'],0)
            self.assertEqual(opened['km_q'],opened['naive_q'])
            self.assertEqual(opened['oracle_total'],closed['oracle_total'])

    def test_cli_deterministic_replay(self):
        with TemporaryDirectory() as d:
            path = Path(d)
            args = ['study','--out',d,'--seeds','2','--train','32','--test','128']
            main(args)
            saved = (path/'trials.csv').read_bytes()
            main(args)
            self.assertEqual((path/'trials.csv').read_bytes(),saved)
            with (path/'summary.csv').open() as f:
                groups = list(csv.DictReader(f))
            self.assertEqual(len(groups),4)
            for row in groups:
                self.assertEqual(sum(int(row[k]) for k in ('wins','ties','losses')),2)

    def test_cli_from_other_directory_and_bad_input(self):
        with TemporaryDirectory() as d:
            cmd = [sys.executable,str(ROOT/'stockout.py'),'fit']
            p = subprocess.run(cmd+[str(ROOT/'fixtures/ties.csv')],cwd=d,capture_output=True,text=True)
            self.assertEqual(p.returncode,0,p.stderr)
            self.assertIsNone(json.loads(p.stdout)['km'])
            bad = Path(d)/'bad.csv'
            bad.write_text('sales,cap\n6,5\n')
            p = subprocess.run(cmd+[str(bad)],cwd=d,capture_output=True,text=True)
            self.assertNotEqual(p.returncode,0)
            self.assertIn('line 2',p.stderr)

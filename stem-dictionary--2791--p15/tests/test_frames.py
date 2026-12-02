import csv
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from scipy.io import wavfile
import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def invoke(*args):
    return subprocess.run([sys.executable, str(ROOT/'stems.py'), *map(str,args)],capture_output=True,text=True)


class FrameLabels(unittest.TestCase):
    def test_all_metadata_names_are_legal_stem_labels(self):
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            names = ['ambiguous_fraction','center_seconds','stft_energy','竹笛','fit_residual_fraction']
            for name in names:
                dest = base/'train'/name
                dest.mkdir(parents=True)
                shutil.copy(ROOT/'examples/train/reed/64.wav', dest/'solo.wav')
            model = base/'model.npz'
            self.assertEqual(invoke('train',base/'train',model).returncode,0)
            shutil.rmtree(base/'train')
            p = invoke('separate',model,ROOT/'examples/round/mix.wav',base/'out')
            self.assertEqual(p.returncode,0,p.stderr)
            with (base/'out/frames.csv').open() as f:
                r = csv.DictReader(f)
                self.assertEqual(len(r.fieldnames),len(set(r.fieldnames)))
                rows = list(r)
            self.assertAlmostEqual(float(rows[1]['center_seconds']),128/12000,places=6)
            self.assertAlmostEqual(sum(float(rows[1]['source:'+name]) for name in names),1.0)
            for name in names:
                self.assertEqual(len(wavfile.read(base/'out'/f'{name}.wav')[1]),39600)

    def test_upgrade_old_duplicate_header_by_position(self):
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            (base/'report.json').write_text(json.dumps({'names':['center_seconds','竹笛'],'frames':2}))
            source = 'center_seconds,stft_energy,ambiguous_fraction,center_seconds,竹笛\n0,4,.5,.6,.4\n.125,1,.1,.25,.75\n'
            (base/'frames.csv').write_text(source)
            dest = base/'readable.csv'
            p = invoke('frames',base,dest)
            self.assertEqual(p.returncode,0,p.stderr)
            with dest.open() as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(float(rows[1]['center_seconds']),.125)
            self.assertEqual(float(rows[1]['source:center_seconds']),.25)
            self.assertEqual(float(rows[1]['source:竹笛']),.75)
            self.assertEqual((base/'frames.csv').read_text(),source)

    def test_current_reader_accepts_archived_v1_table(self):
        with tempfile.TemporaryDirectory() as td:
            dest = Path(td)/'copy.csv'
            p = invoke('frames',ROOT/'evidence/v1/bench/round',dest)
            self.assertEqual(p.returncode,0,p.stderr)
            with dest.open() as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows),311)
            self.assertIn('source:glass',rows[0])

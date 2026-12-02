import csv
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
import wave

import numpy as np

from passage import RATE

class InputAndAudition(unittest.TestCase):
    def run_profile(self, root, rows, *args):
        profile = root/'ridge.csv'
        profile.write_text('distance_m,height_m\n'+rows)
        return subprocess.run([sys.executable,'-B','passage.py',str(root/'out'),'--profile',str(profile),
                               '--seconds','4','--relief','30',*args],capture_output=True,text=True)

    def test_malformed_rows_never_publish(self):
        for line in ['1,30,5', '2,', '2,NaN', '0,1']:
            with self.subTest(line=line), TemporaryDirectory() as tmp:
                root=Path(tmp)
                p=self.run_profile(root,'0,20\n'+line+'\n')
                self.assertEqual(p.returncode,2)
                self.assertIn('line 3',p.stderr)
                self.assertFalse((root/'out').exists())

    def test_dense_profile_preserves_events_and_separates_audition(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            p=self.run_profile(root,'0,0\n100,100\n100.001,0\n100.002,100\n200,0\n','--audition','1','3')
            self.assertEqual(p.returncode,0,p.stderr)
            info=json.loads(p.stdout)
            self.assertEqual(info['overlapping_neighbors'],2)
            with (root/'out/audition.csv').open() as stream:
                rows=list(csv.DictReader(stream))
            self.assertEqual([int(r['audition_frame']) for r in rows],[0,2*RATE,4*RATE])
            with wave.open(str(root/'out/audition.wav')) as wav:
                self.assertEqual(wav.getnframes(),6*RATE)
                samples=np.frombuffer(wav.readframes(6*RATE),dtype='<i2').reshape(3,2*RATE,2)
            self.assertTrue(np.all(samples[:,int(1.36*RATE):] == 0))
            self.assertLess(np.max(np.abs(samples)),32767)
            self.assertTrue(np.all(np.max(np.abs(samples),axis=(1,2)) > 1000))

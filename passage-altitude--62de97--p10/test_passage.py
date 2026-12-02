import csv
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import wave

import numpy as np

from passage import RATE, render
from terrain import landscape, landmarks, load_profile


class JourneyChecks(unittest.TestCase):
    def test_hysteresis_and_interpolation(self):
        x=np.arange(7.)
        z=np.array([10.,80.,78.,79.,25.,85.,10.])
        observed=landmarks(x,z,30)
        self.assertEqual([(t.kind,t.distance) for t in observed],[('summit',1),('col',4),('summit',5)])
        dense=np.linspace(0,6,151)
        self.assertEqual(observed,landmarks(dense,np.interp(dense,x,z),30))
        self.assertFalse(landmarks(x,z*0,30))

    def test_seeds(self):
        a,b=landscape(61); c,d=landscape(61)
        np.testing.assert_array_equal(b,d)
        self.assertFalse(np.array_equal(b, landscape(60)[1]))

    def test_export_reopen_and_pan(self):
        for rise in [True,False]:
            x=np.array([0.,100.,200.])
            z=np.array([0.,100.,200.]) if rise else np.array([200.,100.,0.])
            with TemporaryDirectory() as tmp:
                root=Path(tmp)
                record=render(root,x,z,4,10)
                np.testing.assert_array_equal(load_profile(root/'profile.csv')[1],z)
                with wave.open(str(root/'journey.wav')) as f:
                    self.assertEqual((f.getnframes(),f.getframerate(),f.getnchannels()),(4*RATE,RATE,2))
                    y=np.frombuffer(f.readframes(f.getnframes()),dtype='<i2').reshape(-1,2)
                rms=np.mean(y.astype(float)**2,axis=0)
                self.assertEqual(bool(rms[1]>rms[0]),rise)
                self.assertLess(abs(y).max(),32767)
                self.assertEqual(record['landmarks'],0)

    def test_timecode_and_repeat(self):
        x=np.array([0.,1.,2.]); z=np.array([0.,100.,0.])
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            first=render(root,x,z,4,10)
            self.assertEqual(render(root,x,z,4,10),first)
            with (root/'landmarks.csv').open() as f:
                [event]=csv.DictReader(f)
            self.assertEqual(int(event['sample']),round(1.45*RATE))
            self.assertEqual(event['kind'],'summit')


if __name__ == '__main__':
    unittest.main()

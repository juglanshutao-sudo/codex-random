"""Transfer a complete physical cycle between source and target sampling grids."""
import json
from pathlib import Path
import tempfile
import unittest

import numpy as np
from scipy.io import wavfile

import table_reed as tr


class ImportGeometry(unittest.TestCase):
    def roundtrip(self, size, target, design, expected, tolerance=2e-7):
        with tempfile.TemporaryDirectory() as root:
            root = Path(root)
            src, out = root/"single.wav", root/"voice.json"
            wavfile.write(src, 44100, design(np.arange(size)/size).astype(np.float32))
            report = tr.recover(src,out,size,-120,target)
            recipe = json.loads(out.read_text())
            tr.build(out,root/"bank")
            _, data = tr.open_bank(root/"bank")
            self.assertLess(np.max(abs(data[0]-expected(np.arange(recipe["size"])/recipe["size"]))), tolerance)
            return recipe, report

    def test_odd_last_bin_survives_and_target_can_upsample(self):
        # Last bin of an odd input has both sine and cosine components.
        def voice(t):
            return .2+.3*np.sin(2*np.pi*78*t+.41)-.2*np.cos(2*np.pi*8*t)
        recipe, report=self.roundtrip(157,None,voice,voice)
        self.assertEqual(recipe["size"],256)
        self.assertIn("157 → 256",report)

    def test_source_nyquist_becomes_ordinary_cosine(self):
        def voice(t):
            return .36*np.cos(2*np.pi*50*t)+.13*np.sin(2*np.pi*7*t)
        recipe,_=self.roundtrip(100,2048,voice,voice)
        h,a,phase=recipe["keys"][0]["partials"][-1]
        self.assertEqual(h,50)
        self.assertAlmostEqual(a,.36,places=6)
        self.assertAlmostEqual(phase,90,places=5)

    def test_downsize_discards_high_and_nyquist_quadrature_with_report(self):
        def kept(t):
            return .09 + .19*np.sin(2*np.pi*5*t+.3)+.1*np.cos(2*np.pi*32*t)
        def source(t):
            return kept(t)+.16*np.sin(2*np.pi*32*t)+.12*np.cos(2*np.pi*60*t+.02)
        recipe,report=self.roundtrip(173,64,source,kept)
        self.assertAlmostEqual(recipe["keys"][0]["nyquist_cos"],.1,places=6)
        self.assertAlmostEqual(float(report.split("max omitted RMS ")[1].split()[0]),
                               np.hypot(.16,.12)/np.sqrt(2),places=6)

    def test_truncated_source_that_looks_like_complete_cycles_is_rejected(self):
        with tempfile.TemporaryDirectory() as root:
            src = Path(root)/"pair.wav"
            wavfile.write(src, 44100, np.arange(256,dtype=np.int16))
            src.write_bytes(src.read_bytes()[:-256])
            output = Path(root)/"damaged.json"
            with self.assertRaisesRegex(ValueError, "unreadable WAV"):
                tr.recover(src,output,128,-120)
            self.assertFalse(output.exists())

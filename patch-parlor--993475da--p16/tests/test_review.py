import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import numpy as np
from PIL import Image

import patch_parlor as pp

ROOT = Path(__file__).resolve().parents[1]


class ReviewedInputs(unittest.TestCase):
    def test_native_and_big_endian_gray_preserve_full_range(self):
        values = [[0, 128, 129, 257, 32767, 32768, 65406, 65535]]
        expected = [0, 0, 1, 1, 127, 128, 254, 255]
        with tempfile.TemporaryDirectory() as directory:
            for order, suffix in [('<', 'png'), ('>', 'tif'), ('<', 'tiff')]:
                path = Path(directory)/f'gradient.{suffix}'
                Image.fromarray(np.array(values,dtype=order+'u2')).save(path)
                pixels = pp.read_source(path)
                self.assertEqual(pixels.shape, (1,len(expected),3))
                np.testing.assert_array_equal(pixels[0,:,0], expected)
                for channel in (1,2):
                    np.testing.assert_array_equal(pixels[0,:,channel], expected)

    def test_partial_range_16bit_photo_survives_export_and_replay(self):
        yy,xx = np.indices((64,64))
        values = (((xx//4+yy//4)%2)*30000+(xx+8)*300+yy*40).astype(np.uint16)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            src = root/'native16.png'
            result = root/'result'
            Image.fromarray(values).save(src)
            base = [sys.executable,str(ROOT/'patch_parlor.py')]
            subprocess.run(base+['make',str(src),str(result),'--width','84','--height','72',
                                 '--patch','24','--overlap','6','--candidates','30'],
                           capture_output=True,check=True)
            subprocess.run(base+['replay',str(src),str(result/'trace.json'),str(root/'replay.png')],
                           capture_output=True,check=True)
            with Image.open(result/'quilt.png') as im, Image.open(root/'replay.png') as replayed:
                self.assertEqual(im.tobytes(),replayed.tobytes())
                raster=np.asarray(im)[:,:,0]
            levels=(values.astype(np.uint32)+128)//257
            self.assertGreater(np.unique(raster).size,100)
            self.assertTrue(np.isin(raster,np.unique(levels)).all())
            self.assertEqual(int(levels.min()),9)
            self.assertEqual(int(levels.max()),209)

    def test_malformed_top_level_has_actionable_cli_diagnostic(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            for val in [None, [], False, 'hello']:
                trace = path/'trace.json'
                trace.write_text(json.dumps(val))
                out = path/'out.png'
                result = subprocess.run(
                    [sys.executable,str(ROOT/'patch_parlor.py'),'replay',
                     str(ROOT/'samples/brick.png'), str(trace), str(out)],
                    capture_output=True, text=True)
                self.assertEqual(result.returncode, 2)
                self.assertIn('trace must be a JSON object',result.stderr)
                self.assertNotIn('Traceback',result.stderr)
                self.assertFalse(out.exists())


class GuidedQuilting(unittest.TestCase):
    def test_estimate_on_exact_two_axis_pattern(self):
        motif = np.random.default_rng(199).integers(0,256,(9,7,3),dtype=np.uint8)
        src = np.tile(motif,(6,8,1))
        self.assertEqual(pp.resolve_lattice('auto',src),(7,9))
        self.assertEqual(pp.resolve_lattice('11x5',src),(11,5))
        self.assertIsNone(pp.resolve_lattice('auto',np.zeros_like(src)))
        with self.assertRaisesRegex(ValueError,'lattice'):
            pp.resolve_lattice('0x6',src)

    def test_exact_phase_and_replay_on_structured_rgb(self):
        motif = np.random.default_rng(4).integers(0,256,(9,7,3),dtype=np.uint8)
        src = np.tile(motif,(7,9,1))
        cfg = pp.Settings(107,89,31,9,40,0.0,101,lattice='auto')
        result = pp.quilt(src,cfg)
        sx,sy = result.trace['placements'][0]['source_xy']
        yy,xx = np.indices((cfg.height,cfg.width))
        np.testing.assert_array_equal(result.image,motif[(yy+sy)%9,(xx+sx)%7])
        np.testing.assert_array_equal(result.image,pp.replay(src,result.trace))
        self.assertEqual(result.trace['lattice_period_xy'],[7,9])

    def test_paired_baseline_and_budget_are_fixed(self):
        src = pp.read_source(ROOT/'samples/brick.png')
        options = dict(width=145,height=130,patch=52,overlap=13,candidates=60,seed=23)
        before = pp.quilt(src, pp.Settings(**options))
        after = pp.quilt(src, pp.Settings(**options,lattice='auto'))
        np.testing.assert_array_equal(before.naive,after.naive)
        self.assertEqual([p['candidates'] for p in before.trace['placements']],
                         [p['candidates'] for p in after.trace['placements']])


class ExhaustiveSearch(unittest.TestCase):
    def test_fft_scores_match_integer_oracle_at_every_source_origin(self):
        rng=np.random.default_rng(358)
        src=rng.integers(0,256,(18,21,3),dtype=np.uint8)
        spectra=pp.SourceSpectrum(src)
        for h,w,top,left in ((8,10,0,3),(8,7,3,0),(6,8,2,3),(4,9,3,2)):
            old=rng.integers(0,256,(h,w,3),dtype=np.uint8)
            rows,cols=np.indices((19-h,22-w))
            expected=pp.scores(src,old,cols.ravel(),rows.ravel(),top,left)
            np.testing.assert_array_equal(spectra.scores(old,top,left).ravel(),expected)

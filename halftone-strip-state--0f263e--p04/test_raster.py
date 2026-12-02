import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import numpy as np
from PIL import Image

from experiment import measured
from raster import boundaries, pack_state, scan, strips, unpack_state


class StripTests(unittest.TestCase):
    def test_separate_pixel_array_oracle(self):
        from fractions import Fraction as F
        image = np.random.default_rng(819).integers(0,256,(11,9),dtype='uint8')
        rows = [[F(int(g),255) for g in row] for row in image]
        expect = np.zeros_like(image)
        for y in range(len(rows)):
            sign = (-1)**y
            for x in (range(9) if sign==1 else reversed(range(9))):
                dot = int(rows[y][x] >= F(1,2)); expect[y,x]=dot
                error = rows[y][x] - dot
                for dx,dy,w in [(sign,0,7),(-sign,1,3),(0,1,5),(sign,1,1)]:
                    if 0<=x+dx<9 and y+dy<len(rows):
                        rows[y+dy][x+dx] += error*w/16
        np.testing.assert_array_equal(scan(image,0,len(image))[0],expect)

    def test_full_equivalence_for_sizes_parities_and_cuts(self):
        for h,w in [(1,1),(17,1),(1,13),(32,20),(33,19)]:
            im=np.random.default_rng(h).integers(0,256,(h,w),dtype='uint8')
            ref,_=scan(im,0,h)
            for height in [1,4,9,33,65]:
                for phase in [0,height-1]:
                    np.testing.assert_array_equal(strips(im,height,phase,'carry'),ref)

    def test_split_process_and_reject_wrong_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); im=np.random.default_rng(2).integers(0,256,(37,23),dtype='uint8')
            src=root/'src.png'; Image.fromarray(im).save(src)
            def invoke(*args):
                cmd=[sys.executable, str(Path(__file__).with_name('strip_lab.py')), 'part',str(src), *[str(a) for a in args]]
                return subprocess.run(cmd, capture_output=True, text=True, env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1'))
            ck=root/'state.json'; first=root/'a.png'; last=root/'b.png'
            self.assertEqual(invoke('--until',13,'--state-out',ck,'--out',first).returncode,0)
            self.assertEqual(invoke('--resume',ck,'--out',last).returncode,0)
            def dots(path):
                with Image.open(path) as img:
                    return np.array(img)
            np.testing.assert_array_equal(np.vstack([dots(first),dots(last)]),scan(im,0,len(im))[0])
            im[0,0]^=1; Image.fromarray(im).save(src)
            self.assertEqual(invoke('--resume',ck,'--out',last).returncode,2)

    def test_corrupt_state(self):
        im=np.full((7,12),42,dtype='uint8'); _,row=scan(im,0,3); data=pack_state(im,3,row)
        self.assertEqual(unpack_state(im,data),(3,row)); data['next_row']=2
        with self.assertRaisesRegex(ValueError,'checksum'):
            unpack_state(im,data)

    def test_extreme_flats_and_seam_coordinates(self):
        for tone in [0,255]:
            im=np.full((51,27),tone,dtype='uint8'); bits=strips(im,7,2,'reset')
            self.assertTrue((bits==tone//255).all())
            m,p=measured(im,bits,boundaries(51,7,2),7)
            self.assertEqual(m['seam_rmse'],0); self.assertEqual(m['comb_energy_fraction'],0)
            self.assertEqual(sorted({r['seam_y'] for r in p}),[9,16,23,30,37])

    def test_row_phase_and_input_validation(self):
        self.assertEqual(boundaries(40,16,7),[7,23,39]); self.assertEqual(boundaries(40,16,0),[16,32])
        with self.assertRaises(ValueError): boundaries(40,16,16)
        im=np.full((7,1),42,dtype='uint8')
        with self.assertRaises(ValueError): scan(im,3,3)
        with self.assertRaisesRegex(ValueError,'too few'): measured(im,im,[4],7)


if __name__=='__main__': unittest.main()

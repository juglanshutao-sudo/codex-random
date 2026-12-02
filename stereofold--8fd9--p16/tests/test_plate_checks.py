import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest

from PIL import Image

from stereofold import main


class PlateChecks(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.bundle = self.root/'print'
        source = self.root/'depth.pgm'
        source.write_bytes(b'P5\n180 32\n255\n'+bytes([0]*60+[255]*52+[0]*68)*32)
        self.geo = ['--dpi','25.4','--eye-mm','60','--view-mm','300','--near-mm','150','--far-mm','300']
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(main(['render',str(source),str(self.bundle),'--palette','ink',*self.geo]),0)
        with Image.open(self.bundle/'art.png') as image:
            self.art = image.convert('RGB')

    def check(self, image, status, code):
        path = self.root/'proof.png'
        image.save(path)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(main(['verify',str(self.bundle),'--art',str(path)]),code)
        result = json.loads(out.getvalue())
        self.assertEqual(result['status'],status)
        return result

    def test_transparency_and_opaque_rgba(self):
        im = self.art.convert('RGBA')
        self.check(im,'consistent',0)
        im.putpixel((0,0),(255,255,255,254))
        self.check(im,'nonopaque',1)
        im.putalpha(0)
        self.check(im,'nonopaque',1)

    def test_palette_transparency(self):
        im = self.art.convert('P',palette=Image.Palette.ADAPTIVE,colors=2)
        im.info['transparency'] = 1
        self.check(im,'nonopaque',1)

    def test_short_periods_and_harmonics(self):
        w,h = self.art.size
        for period in (2,5,10):
            im = Image.frombytes('L',(w,h),bytes(255*(x%period==0) for x in range(w))*h)
            result = self.check(im,'ambiguous',1)
            self.assertEqual(result['agreement'],1)
            self.assertTrue(result['ambiguous_shifts_px'])
        self.check(self.art,'consistent',0)

    def test_contrast_and_chroma(self):
        mask = self.art.convert('L').point(lambda v: 255 if v>128 else 0)
        for a,b,status,code in [((10,10,10),(11,11,11),'low_contrast',1),
                                ((180,40,50),(40,110,50),'consistent',0)]:
            im = Image.composite(Image.new('RGB',mask.size,a),Image.new('RGB',mask.size,b),mask)
            self.check(im,status,code)

    def test_tiny_sample_marked_insufficient(self):
        from formats import parse_depth
        from geometry import Geometry, process
        from random import Random
        depth = parse_depth(b'P5\n10 1\n255\n' + bytes(10))
        _, metrics = process(depth,Geometry(25.4,8,3,2,3),rng=Random(2),colors=4)
        self.assertEqual(metrics['status'], 'insufficient')
        self.assertFalse(metrics['passed'])

    def test_unrelated_or_wrong_depth(self):
        from random import Random
        self.check(Image.frombytes('L',self.art.size,Random(88).randbytes(180*32)), 'mismatch',1)
        config = self.bundle/'report.json'
        report = json.loads(config.read_text())
        report['geometry']['view_mm'] = 250
        config.write_text(json.dumps(report))
        self.check(self.art,'mismatch',1)

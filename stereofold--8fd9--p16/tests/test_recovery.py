import random
import unittest
from PIL import Image

from recover import recover


class RecoveryTests(unittest.TestCase):
    def test_blind_two_planes(self):
        w,h = 240,40
        rng = random.Random(537)
        rows = []
        for _ in range(h):
            pat1,pat2 = (rng.randbytes(k) for k in (20,30))
            rows.append(bytes(pat1[x%20] if x<120 else pat2[x%30] for x in range(w)))
        im = Image.frombytes('L',(w,h),b''.join(rows))
        shifts, confidence, visible, report = recover(im,18,32)
        self.assertEqual(shifts.getpixel((55,18)),20)
        self.assertEqual(shifts.getpixel((170,18)),30)
        self.assertEqual(shifts.getpixel((0,18)),0)
        self.assertGreater(report['estimated_cells'],0)
        self.assertEqual(visible.getpixel((0,18))[1],0)

    def test_equal_period_competitors_have_no_evidence(self):
        w,h = 160,32
        im = Image.frombytes('L',(w,h),bytes([5,200]*(w//2))*h)
        shifts, confidence, visible, report = recover(im,20,30)
        self.assertEqual(report['estimated_cells'],0)
        self.assertEqual(shifts.getextrema(),(0,0))

    def test_insufficient_search_window(self):
        with self.assertRaises(ValueError):
            recover(Image.new('RGB',(30,30)),22,22)

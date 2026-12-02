from fractions import Fraction
from math import floor, ceil
from pathlib import Path
import unittest
from PIL import Image

from stripecheck import scan

SAMPLES = Path(__file__).resolve().parents[1]/"samples"


def narrow_row(image, at, pitch, phase):
    with Image.open(SAMPLES/image) as im:
        modules = [im.getpixel((at(i),42)) for i in range(95)]
    start = 30+Fraction(phase,20)
    result = bytearray()
    for x in range(ceil(start+95*pitch+30)):
        i = floor((x+Fraction(1,2)-start)/pitch)
        result.append(modules[i] if 0<=i<95 else 255)
    return result


class Pitch(unittest.TestCase):
    def test_pixel_center_quantization(self):
        for p in ("1.5","1.51","1.6","1.75"):
            for phase in range(20):
                with self.subTest(p=p,phase=phase):
                    row=narrow_row("commons.png",lambda i:21+2*i,Fraction(p),phase)
                    got=scan(row,0)
                    self.assertEqual(got.get("decoded"),"6005809655035")
                    self.assertEqual(got["issues"],[])

    def test_real_bad_checksum_survives_fitting(self):
        row=narrow_row("checksum.png",lambda i:round(98+(i+.5)*3.5),Fraction("1.6"),11)
        got=scan(row,0)
        self.assertEqual(got["candidate"],"4006381333930")
        self.assertEqual(got["issues"],["checksum"])

    def test_unfit_geometry_is_not_bad_checksum(self):
        row=narrow_row("commons.png",lambda i:21+2*i,Fraction("1.51"),8)
        row[40]=255-row[40]
        self.assertEqual(scan(row,0)["issues"],["resolution_uncertain"])

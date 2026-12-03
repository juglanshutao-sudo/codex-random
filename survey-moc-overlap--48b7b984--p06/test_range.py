from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import moc


class SpatialRange(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            cls.fits = moc.fits_module()
        except ValueError:
            raise unittest.SkipTest("optional FITS dependency unavailable")

    def encode(self, values, fmt="K", **headers):
        col = self.fits.Column(name="RANGE", format=fmt, array=values)
        table = self.fits.BinTableHDU.from_columns([col])
        table.header.update(MOCVERS="2.0", MOCDIM="SPACE", ORDERING="RANGE",
                            COORDSYS="C", MOCORD_S=29)
        table.header.update(headers)
        f = BytesIO()
        table.writeto(f)
        return f.getvalue()

    def test_valid_endpoints(self):
        cases = [([], 0, []), ([0, moc.SKY], 0, [(0, moc.SKY)]),
                 ([moc.SKY-1, moc.SKY], 29, [(moc.SKY-1, moc.SKY)]),
                 ([0, 4, 4, 8], 28, [(0, 8)]), ([0, 1, 2, 3], 29, [(0, 1), (2, 3)])]
        for endpoints, nominal, wanted in cases:
            with self.subTest(endpoints=endpoints):
                data = self.encode(endpoints, MOCORD_S=nominal)
                spans, order, actual, mentions, encoding = moc.parse_fits(data)
                self.assertEqual(moc.normalize(spans), wanted)
                self.assertEqual((order, actual, mentions, encoding),
                                 (nominal, None, None, "FITS/RANGE"))

    def test_invalid_endpoints_and_metadata(self):
        cases = [([0], {}, "even"), ([0, 0], {}, "lower"), ([2, 1], {}, "lower"),
                 ([-1, 1], {}, "lower"), ([0, moc.SKY+1], {}, "lower"),
                 ([0, 3, 2, 4], {}, "overlap"), ([3, 4, 0, 1], {}, "out of order"),
                 ([0, 1], {"MOCORD_S":28}, "finer"), ([0, 4], {"TNULL1":0}, "null"),
                 ([0, 4], {"TSCAL1":2}, "scaled"), ([0, 4], {"MOCVERS":"1.1"}, "MOCVERS"),
                 ([0, 4], {"MOCDIM":"TIME"}, "MOCDIM"),
                 ([0, 4], {"MOCDIM":"TIME.SPACE"}, "MOCDIM"),
                 ([0, 4], {"COORDSYS":"G"}, "ICRS")]
        for values, headers, message in cases:
            with self.subTest(values=values, headers=headers), self.assertRaisesRegex(ValueError, message):
                moc.parse_fits(self.encode(values, **headers))
        for fmt in ("J", "D", "2K"):
            values = [[0, 4]] if fmt == "2K" else [0, 4]
            with self.subTest(fmt=fmt), self.assertRaisesRegex(ValueError, "64-bit"):
                moc.parse_fits(self.encode(values, fmt))

    def test_mixed_inputs_to_range(self):
        with TemporaryDirectory() as td:
            folder = Path(td)
            a, b = folder/"a.fits", folder/"b.moc"
            a.write_bytes(self.encode([moc.SKY-1, moc.SKY]))
            b.write_text("0/0-11")
            for op, sizes in (("intersection", [1]), ("union", [moc.SKY]), ("difference", [])):
                out = folder/op
                report = moc.deliver(a,b,op,out,"both","range")
                self.assertEqual(report["inputs"]["A"]["input_range_pairs"], 1)
                packed, metadata = moc.load(out/"footprint.fits")
                self.assertEqual([(hi-lo) for lo,hi in packed], sizes)
                self.assertEqual(packed, moc.load(out/"footprint.moc")[0])
                self.assertEqual(metadata["format"], "FITS/RANGE")

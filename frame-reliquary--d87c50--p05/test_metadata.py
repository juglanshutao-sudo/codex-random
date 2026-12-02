import struct
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import zlib
from PIL import Image, ImageCms
from make_samples import record, witness
from reliquary import Invalid, SIGNATURE, chunks, export


def one_png(depth, model, extras, pixels):
    header = struct.pack(">2I5B", 1, 1, depth, model, 0, 0, 0)
    ctl = struct.pack(">5I2H2B", 0, 1, 1, 0, 0, 1, 1, 0, 0)
    blocks = [(b"IHDR", header), *extras, (b"acTL", struct.pack(">II", 1, 1)),
              (b"fcTL", ctl), (b"IDAT", zlib.compress(b"\0" + pixels)), (b"IEND", b"")]
    return SIGNATURE + b"".join(record(kind, data) for kind, data in blocks)


class MetadataTests(unittest.TestCase):
    def test_invalid_metadata_leaves_no_stills(self):
        invalid = [
            (8,6,[(b"gAMA", b"\1")]), (8,6,[(b"gAMA", bytes(4))]),
            (8,6,[(b"tRNS", bytes(6))]), (8,4,[(b"PLTE", bytes(3))]),
            (2,3,[(b"PLTE", bytes(15))]), (2,3,[(b"tRNS", b"\0")]),
            (2,3,[(b"PLTE", bytes(6)), (b"tRNS", bytes(3))]),
            (4,0,[(b"tRNS", bytes([0,16]))]), (8,2,[(b"tRNS", bytes(2))]),
            (8,6,[(b"sRGB", b"\4")]), (8,6,[(b"cHRM", b"")]),
            (8,6,[(b"pHYs", bytes(8)+b"\2")]), (8,6,[(b"iCCP", b"x\0\0"+zlib.compress(b"x"))]),
            (8,6,[(b"cICP", bytes([1,13,2,1]))]), (8,6,[(b"cLLI", bytes(4))]),
            (8,6,[(b"mDCV", bytes(16))]), (8,3,[(b"PLTE", bytes(3))])]
        with TemporaryDirectory() as tmp:
            source, target = Path(tmp) / "bad.png", Path(tmp) / "out"
            for depth, model, extras in invalid:
                with self.subTest(depth=depth, model=model, extras=extras):
                    source.write_bytes(one_png(depth, model, extras, b"\xff"))
                    with self.assertRaises(Invalid):
                        export(source, target)
                    self.assertFalse(target.exists())
                    self.assertFalse(list(Path(tmp).glob(".reliquary-*")))

    def test_reopen_every_metadata_bearing_still(self):
        icc = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
        fields = {b"gAMA": struct.pack(">I",45455), b"pHYs": struct.pack(">IIB",3600,3600,1),
                  b"iCCP": b"Display RGB\0\0" + zlib.compress(icc)}
        with TemporaryDirectory() as tmp:
            src, out = Path(tmp)/"test.png", Path(tmp)/"out"
            base = witness()
            src.write_bytes(base[:33] + b"".join(record(k,v) for k,v in fields.items()) + base[33:])
            m = export(src, out)
            self.assertEqual(len(m["frames"]), 4)
            for frame in m["frames"]:
                payload = (out/frame["file"]).read_bytes()
                self.assertEqual({k:bytes(p) for _,k,p in chunks(payload) if k in fields}, fields)
                with Image.open(BytesIO(payload)) as im:
                    im.load()
                    self.assertEqual(im.info["icc_profile"], icc)
                    self.assertEqual(im.info["gamma"], 0.45455)
                    self.assertEqual(im.size, (3,1))

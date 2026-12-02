from fractions import Fraction
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib
from PIL import Image

import make_samples as sample
import reliquary as fr

R, B, G, T = (255,0,0,255), (127,0,128,255), (0,255,0,255), (0,0,0,0)
EXPECTED = [R,R,R, R,B,R, R,R,G, T,R,T]


class ExportTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def run_export(self, blob):
        src = self.root / "input.png"
        src.write_bytes(blob)
        out = self.root / "stills"
        fr.export(src, out)
        return out, json.loads((out / "manifest.json").read_text())

    def test_semantics_and_exact_timeline(self):
        out, m = self.run_export(sample.witness())
        pixels = []
        for row in m["frames"]:
            raw = (out / row["file"]).read_bytes()
            self.assertEqual(sha256(raw).hexdigest(), row["sha256"])
            with Image.open(BytesIO(raw)) as im:
                pixels.extend(struct.iter_unpack("4B", im.tobytes()))
        self.assertEqual(pixels, EXPECTED)
        self.assertEqual(m["frames"][1]["delay_raw"], [1,0])
        self.assertEqual([Fraction(x["start_s"]) for x in m["frames"]],
                         [0,Fraction(1,3),Fraction(103,300),Fraction(103,300)])
        self.assertEqual(m["cycle_s"], "51/100")
        self.assertEqual(m["source_sha256"], sha256(sample.witness()).hexdigest())

    def test_partial_first_frame_from_blank_and_first_previous(self):
        tiny = Image.new("RGBA", (1,1), "red")
        poster = Image.new("RGBA", (3,1), "yellow")
        blob = sample.animation(poster.size, [(tiny,1,0,1,1,2,1),(tiny,2,0,1,1,0,0)], poster)
        out, m = self.run_export(blob)
        self.assertTrue(m["separate_poster"])
        for row, expected in zip(m["frames"], [[T,R,T],[T,T,R]], strict=True):
            with Image.open(out / row["file"]) as im:
                self.assertEqual(list(struct.iter_unpack("4B", im.tobytes())), expected)

    @unittest.skipUnless(shutil.which("ffmpeg"), "FFmpeg required for independent pixel oracle")
    def test_ffmpeg_both_poster_modes(self):
        for name in ("operations.apng", "operations-poster.apng"):
            src = sample.ROOT / "samples" / name
            raw = subprocess.check_output(["ffmpeg","-v","error","-i",str(src),"-vf","setpts=N/TB","-fps_mode","passthrough",
                                           "-f","rawvideo","-pix_fmt","rgba","-"])
            self.assertEqual(raw, b"".join(bytes(pixel) for pixel in EXPECTED))
            out = self.root / name
            m = fr.export(src, out)
            imgs = []
            for row in m["frames"]:
                with Image.open(out / row["file"]) as im:
                    imgs.append(im.tobytes())
            self.assertEqual(b"".join(imgs), raw)

    def test_low_depth_grayscale_transparency(self):
        s = struct.pack
        record = sample.record
        data = (fr.SIGNATURE + record(b"IHDR", s(">2I5B",2,1,2,0,0,0,0)) +
                record(b"tRNS", s(">H",1)) + record(b"acTL", s(">II",1,0)) +
                record(b"fcTL", s(">5I2H2B",0,2,1,0,0,1,10,0,0)) +
                record(b"IDAT", zlib.compress(bytes([0,0b01100000]))) + record(b"IEND", b""))
        out, m = self.run_export(data)
        with Image.open(out / m["frames"][0]["file"]) as im:
            self.assertEqual(list(struct.iter_unpack("2B", im.tobytes())), [(85,0),(170,255)])

    def test_corruption_and_existing_output(self):
        src = self.root / "bad.apng"
        out = self.root / "stills"
        valid = sample.witness()
        variants = [valid[:-4], valid+b"x"]
        for field, transform in [(b"fdAT", lambda p: b"\0\0\0\xff"+p[4:]),
                                 (b"fdAT", lambda p: p[:4]+b"x"*len(p[4:])),
                                 (b"fcTL", lambda p: p[:4]+b"\x7f\0\0\0"+p[8:]),
                                 (b"acTL", lambda p: b"\0\0\0\x06"+p[4:])]:
            parts = [fr.SIGNATURE]
            for _,kind,data in fr.chunks(valid):
                raw = bytes(data)
                parts.append(sample.record(kind, transform(raw) if kind == field else raw))
            variants.append(b"".join(parts))
        variants.append(valid[:-2]+bytes(2))
        for blob in variants:
            src.write_bytes(blob)
            run = subprocess.run([sys.executable,fr.__file__,src,out], capture_output=True)
            self.assertEqual(run.returncode, 2, run.stderr)
            self.assertFalse(out.exists())
            self.assertFalse(list(self.root.glob(".reliquary-*")))
        out.mkdir()
        marker = out / "owner.txt"
        marker.write_text("keep")
        src.write_bytes(valid)
        with self.assertRaisesRegex(fr.Invalid, "already exists"):
            fr.export(src, out)
        self.assertEqual(marker.read_text(), "keep")


if __name__ == "__main__":
    unittest.main()

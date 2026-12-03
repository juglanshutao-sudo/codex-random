"""Verify output against hand-labeled pixels and a production framework asset."""
import io
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zlib

from PIL import Image

from aapt_compare import read_compiled_geometry
from compiler_probe import boundary_image
from nineproof import BLACK, WHITE, export, load_source, parse_border, render

ROOT = Path(__file__).resolve().parent
AOSP = ROOT / "samples/btn_default_normal.9.png"


def marked(background=(0, 0, 0, 0)):
    image = Image.new("RGBA", (8, 5), background)
    for y in range(1, 4):
        for x in range(1, 7):
            image.putpixel((x, y), (10*x, 25*y, 90, 150+x))
    for pt in [(2, 0), (4, 0), (5, 0), (0, 2), (3, 4), (4, 4), (7, 2)]:
        image.putpixel(pt, BLACK)
    return image


class ProofTests(unittest.TestCase):
    def test_real_asset(self):
        with tempfile.TemporaryDirectory() as temp:
            dest = Path(temp)/"proof"
            report = export(AOSP, [(24,48), (120,56), (11,18)], dest)
            self.assertEqual(report["source_geometry"]["padding_ltrb"], [11,7,11,11])
            with Image.open(dest/"24x48.png") as sample:
                body = load_source(AOSP).crop((1,1,25,49))
                self.assertEqual(sample.tobytes(), body.tobytes())
            self.assertEqual(report["proofs"][1]["content_ltrb"], [11,7,109,45])
            self.assertIsNone(report["proofs"][2]["content_ltrb"])
            with Image.open(dest/"120x56.png") as big:
                self.assertEqual(big.crop((0,0,5,4)).tobytes(), body.crop((0,0,5,4)).tobytes())
                self.assertEqual(big.crop((115,48,120,56)).tobytes(), body.crop((19,40,24,48)).tobytes())

    def test_color_gold(self):
        image = marked()
        body = image.crop((1, 1, 7, 4))
        pixels, proof = render(body, parse_border(image), (11, 5))
        # Independent manual reading. B repeated 3 times, D twice, E thrice.
        for y, sy in enumerate([0, 1, 1, 1, 2]):
            for x, sx in enumerate([0,1,1,1,2,3,3,4,4,4,5]):
                self.assertEqual(pixels.getpixel((x,y)), body.getpixel((sx,sy)))
        self.assertEqual(proof["content_ltrb"], [2, 1, 9, 4])

    def test_minimum_and_default_padding(self):
        image = marked(WHITE)
        for xy in ((3,4), (4,4), (7,2)):
            image.putpixel(xy, WHITE)
        info = parse_border(image)
        self.assertEqual(info["padding_from_xy"], ["stretch envelope"]*2)
        self.assertEqual(info["padding_ltrb"], [1,1,1,1])
        body = image.crop((1,1,7,4))
        result, _ = render(body, info, (3,2))
        self.assertEqual([p[0] for p in result.crop((0,0,3,1)).get_flattened_data()], [10,30,60])
        with self.assertRaisesRegex(ValueError, "fixed extent 3"):
            render(body, info, (2,2))

    def test_bad_markers_located(self):
        for xy, color, match in [((7,4), BLACK, "corner"), ((1,4), BLACK, "fragmented"),
                                 ((1,0), (255,0,0,255), r"top.*1, 0"), ((1,0), WHITE, "top")]:
            with self.subTest(xy=xy, color=color):
                image = marked()
                image.putpixel(xy,color)
                with self.assertRaisesRegex(ValueError, match):
                    parse_border(image)

    def test_batch_failure_and_existing_output(self):
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp)/"proof"
            cmd = [sys.executable, "-B", str(ROOT/"nineproof.py"), str(AOSP), "24x48", "1x1", "--out", str(out)]
            p = subprocess.run(cmd, capture_output=True, text=True)
            self.assertEqual(p.returncode,2)
            self.assertIn("width: target 1 smaller than fixed extent 10", p.stderr)
            self.assertFalse(out.exists())
            out.mkdir()
            with self.assertRaisesRegex(ValueError, "already exists"):
                export(AOSP, [(24,48)], out)

    def test_platform_region_limit(self):
        # Alternate fixed/stretch source pixels. Every pixel forms one segment.
        for w, h, accepted in [(13, 13, False), (127, 1, True), (128, 1, False)]:
            with self.subTest(w=w, h=h), tempfile.TemporaryDirectory() as temp:
                img = boundary_image(w, h)
                source = Path(temp)/"grid.9.png"
                out = Path(temp)/"proof"
                img.save(source)
                run = subprocess.run([sys.executable, "-B", str(ROOT/"nineproof.py"), str(source),
                                      f"{w}x{h}", "--out", str(out)], capture_output=True, text=True)
                if accepted:
                    self.assertEqual(run.returncode, 0, run.stderr)
                    self.assertTrue((out/"proof.json").exists())
                else:
                    self.assertEqual(run.returncode, 2)
                    self.assertIn(f"{w} x {h} = {w*h}", run.stderr)
                    self.assertIn("127", run.stderr)
                    self.assertFalse(out.exists())

    def test_unavailable_compiler_does_not_publish(self):
        with tempfile.TemporaryDirectory() as temp:
            dest = Path(temp)/"proof"
            with self.assertRaisesRegex(ValueError, "AAPT2 executable not found"):
                export(AOSP, [(24,48)], dest, Path(temp)/"no-tool")
            self.assertFalse(dest.exists())

    def test_missing_or_short_compiled_chunk(self):
        with self.assertRaisesRegex(ValueError, "no embedded PNG"):
            read_compiled_geometry(b"hello")
        with self.assertRaisesRegex(ValueError, "missing its npTc"):
            read_compiled_geometry(AOSP.read_bytes())
        with self.assertRaisesRegex(ValueError, "truncated"):
            read_compiled_geometry(AOSP.read_bytes()[:30])

    def test_compiled_chunk(self):
        with tempfile.TemporaryDirectory() as temp:
            buf = io.BytesIO()
            marked().save(buf, format="PNG")
            blob = buf.getvalue()
            kind = b"npTc"
            chunk = bytes(4) + kind + zlib.crc32(kind).to_bytes(4,"big")
            path = Path(temp)/"pretend.9.png"
            path.write_bytes(blob[:-12] + chunk + blob[-12:])
            with self.assertRaisesRegex(ValueError, "compiled npTc"):
                load_source(path)


if __name__ == "__main__":
    unittest.main(verbosity=2)

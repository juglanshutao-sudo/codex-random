import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from bitmap_font import read_font
from glyph_ration import audit, proof_bytes


class GlyphTests(unittest.TestCase):
    sample = (ROOT / "tests/offset.bdf").read_bytes()

    def test_negative_bearing_and_clip(self):
        font = read_font(self.sample)
        proof = audit(font, b"f ", 7, 4, 0, 3, 6)
        self.assertEqual(bytes.fromhex("".join(proof["rows_hex"])), bytes([194, 224, 128, 2]))
        line = proof["lines"][0]
        self.assertEqual((line["ink"], line["advance"], line["clipped"]), ([-2, 0, 7, 4], 6, 3))
        self.assertIsNone(line["entries"][1]["ink"])

    def test_source_and_encoding(self):
        f = read_font(self.sample)
        proof = audit(f, "\ufeff f\r\n猫\n\nf".encode(), 12, 24, 2, 3, 6)
        self.assertEqual((proof["chars"], proof["covered"], proof["missing"]), (4, 3, {"U+732B": 1}))
        line = proof["lines"][0]["entries"][1]["bdf_line"]
        self.assertEqual(self.sample.splitlines()[line - 1], b"STARTCHAR f")
        self.assertEqual(proof["lines"][2]["entries"], [])

    def test_invalid_font(self):
        for source, replacement in [(b"ENCODING 32", b"ENCODING 102"), (b"CHARS 2", b"CHARS 3"),
                                    (b"3080", b"30"), (b"ENDFONT", b""), (b'REGISTRY "ISO10646"', b'REGISTRY "JIS"')]:
            with self.subTest(source=source), self.assertRaises(ValueError):
                read_font(self.sample.replace(source, replacement))
        font = read_font(self.sample.replace(b"ENCODING 102", b"ENCODING -1 102"))
        self.assertNotIn(102, font.glyphs)

    def test_cli_roundtrip(self):
        def run(*args):
            return subprocess.run([sys.executable, "-B", str(ROOT / "glyph_ration.py"), *args],
                                  capture_output=True).returncode
        with tempfile.TemporaryDirectory() as d:
            report, image = Path(d) / "report.json", Path(d) / "out.pbm"
            for base, code in (("panel", 3), ("panel-fixed", 0)):
                self.assertEqual(run("check", ROOT/"examples/5x7.bdf", ROOT/f"examples/{base}.txt",
                                     "--size", "64x32", "--out", report, "--strict"), code)
                self.assertEqual(run("show", report, "--pbm", image), 0)
                self.assertEqual(image.read_bytes(), proof_bytes(json.loads(report.read_bytes())))
            bad = Path(d)/"bad.txt"
            bad.write_bytes(b"\xff")
            previous = report.read_bytes()
            self.assertEqual(run("check", ROOT/"examples/5x7.bdf", bad, "--out", report), 2)
            self.assertEqual(previous, report.read_bytes())


if __name__ == "__main__":
    unittest.main()

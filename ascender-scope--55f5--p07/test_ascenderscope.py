import hashlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path

from fontTools.fontBuilder import FontBuilder
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.ttLib import TTCollection, TTFont

from ascenderscope import audit, main

ROOT = Path(__file__).resolve().parent
FIXTURE = ROOT / "examples/adversary.ttf"
REAL = ROOT / "examples/DejaVuSansMono.ttf"


def cli(*args):
    stdout, stderr = io.StringIO(), io.StringIO()
    with redirect_stdout(stdout), redirect_stderr(stderr):
        status = main([str(arg) for arg in args])
    return status, stdout.getvalue(), stderr.getvalue()


class AuditTest(unittest.TestCase):
    def test_analytic_policy_windows_and_ranking(self):
        with TTFont(FIXTURE) as font:
            report = audit(font)
        win, typo, hhea = report["policies"]
        self.assertEqual(report["empty"], ["space"])
        self.assertEqual(report["glyphs_scanned"], 8)
        self.assertTrue(report["use_typo_metrics"])
        self.assertEqual([block["count"] for block in (win, typo, hhea)], [2, 4, 4])
        upper, lower = win["findings"]
        self.assertEqual((upper["name"], upper["y_max"], upper["above"]), ("stack", 980, 80))
        self.assertEqual(upper["codepoints"], ["U+0044", "U+E002"])
        self.assertEqual((lower["name"], lower["codepoints"], lower["below"]), ("deep.alt", [], 40))
        self.assertEqual(typo["line_pair"]["vertical_clearance"], -220)
        self.assertEqual(hhea["line_pair"]["vertical_clearance"], -160)
        self.assertEqual(win["covering_win_values"], {"usWinAscent": 980, "usWinDescent": 390})

    def test_double_sided_point_attachment_and_selection(self):
        with TTFont(FIXTURE) as font:
            row = audit(font, "typo", ["attached"])["policies"][0]["findings"][0]
            self.assertEqual((row["above"], row["below"], row["components"]), (20, 70, ["body", "mark"]))
            self.assertEqual(audit(font, "typo", ["arch"])["policies"][0]["count"], 0)
            self.assertEqual(audit(font, "win", ["space"])["policies"][0]["findings"], [])
            with self.assertRaisesRegex(ValueError, "unknown glyph"):
                audit(font, requested=["bad"])

    def test_windows_missing_and_inverted(self):
        with TTFont(FIXTURE) as font:
            del font["OS/2"]
            result = audit(font)
            self.assertEqual(result["unavailable_policies"], ["win", "typo"])
            self.assertEqual(len(result["policies"]), 1)
            with self.assertRaisesRegex(ValueError, "unavailable"):
                audit(font, "win")
            font["hhea"].ascent = -1000
            with self.assertRaisesRegex(ValueError, "inverted"):
                audit(font)

    def test_cubic_outline(self):
        fb = FontBuilder(1000, isTTF=False)
        names = [".notdef", "cubic"]
        fb.setupGlyphOrder(names)
        fb.setupCharacterMap({0x43: "cubic"})
        fb.setupHorizontalMetrics({name: (500, 0) for name in names})
        fb.setupHorizontalHeader(ascent=800, descent=-200)
        fb.setupNameTable({"familyName": "Cubic Test", "styleName": "Regular"})
        fb.setupOS2(usWinAscent=700, usWinDescent=200)
        chars = {}
        for name in names:
            pen = T2CharStringPen(500, None)
            if name == "cubic":
                pen.moveTo((0, 0))
                pen.curveTo((0, 1000), (200, 1000), (200, 0))
                pen.closePath()
            chars[name] = pen.getCharString()
        fb.setupCFF("CubicTest-Regular", {}, chars, {})
        fb.setupPost()
        binary = io.BytesIO()
        fb.save(binary)
        binary.seek(0)
        with TTFont(binary) as font:
            row = audit(font, "win")["policies"][0]["findings"][0]
        self.assertEqual((row["name"], row["y_max"], row["above"]), ("cubic", 750, 50))

    def test_cli_machine_output_and_exit(self):
        status, stdout, stderr = cli(FIXTURE, "--policy", "win", "--fail-on-overflow", "--format", "json", "--limit", 0)
        self.assertEqual((status, stderr), (1, ""))
        self.assertEqual(len(json.loads(stdout)["policies"][0]["findings"]), 2)
        self.assertEqual(cli(FIXTURE, "--glyph", "arch", "--fail-on-overflow")[0], 0)
        self.assertEqual(cli(FIXTURE, "--face", 0)[0], 2)
        self.assertEqual(cli(ROOT / "README.md")[0], 2)

    def test_collection_face_selection(self):
        with tempfile.TemporaryDirectory() as folder, TTFont(FIXTURE) as font:
            coll = TTCollection()
            coll.fonts = [font, font]
            path = Path(folder) / "example.ttc"
            coll.save(path)
            self.assertEqual(cli(path)[0], 2)
            self.assertEqual(cli(path, "--face", 1)[0], 0)
            self.assertEqual(cli(path, "--face", 2)[0], 2)

    def test_licensed_binary_and_audit(self):
        self.assertEqual(hashlib.sha256(REAL.read_bytes()).hexdigest(), "54bf827eb99404e8f430c330ad30f063334f637eba0109b6a18d4f566a8e9dd8")
        with TTFont(REAL) as font:
            report = audit(font)
        self.assertEqual(report["glyphs_scanned"], 3377)
        self.assertEqual([block["count"] for block in report["policies"]], [415, 1069, 415])
        self.assertEqual(report["policies"][0]["findings"][0]["below"], 284)

    def test_rebuild_exact_fixture(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "rebuilt.ttf"
            subprocess.run([sys.executable, ROOT / "examples/make_fixture.py", path], check=True)
            self.assertEqual(path.read_bytes(), FIXTURE.read_bytes())


if __name__ == "__main__":
    unittest.main()

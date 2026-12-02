import json
from pathlib import Path
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class CalibrationTests(unittest.TestCase):
    film = "step,density\nb,.7\na,.2\nc,1.2\n"
    wedge = "step,wedge_density\nc,.1\nb,.7\na,1.5\n"

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.base = Path(folder.name)
        self.film_path = self.base / "film.csv"
        self.wedge_path = self.base / "wedge.csv"
        self.film_path.write_text(self.film)
        self.wedge_path.write_text(self.wedge)

    def cli(self, *args):
        return subprocess.run([sys.executable, str(ROOT / "wedge.py"), *map(str, args)],
                              capture_output=True, text=True, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})

    def make(self, *options, dest):
        return self.cli("analyze", self.film_path, "--scale", "relative", "--base", ".2",
                        "--base-source", "fixture", "--target", ".25", "--gradient", ".25", ".75",
                        "--out", self.base / dest, *options)

    def test_asymmetric_wedge_matches_by_label_and_survives_reopen(self):
        for incident, dest in (("1.5", "first"), ("2.5", "shift")):
            r = self.make("--wedge", self.wedge_path, "--incident-logh", incident, dest=dest)
            self.assertEqual(r.returncode, 0, r.stderr)
        book_path = self.base / "first" / "session.json"
        book = json.loads(book_path.read_text())
        a = book["result"]
        self.assertEqual([p["logH"] for p in a["curve"]], ["0", "0.8", "1.4"])
        self.assertEqual(a["targets"][0]["logH_ranges"], [["0.4", "0.4"]])
        b = json.loads((self.base / "shift" / "session.json").read_text())["result"]
        self.assertEqual(b["targets"][0]["logH_ranges"], [["1.4", "1.4"]])
        self.assertEqual(a["gradient"]["value"], b["gradient"]["value"])
        self.assertAlmostEqual(float(a["gradient"]["value"]), .5 / .7)
        self.assertIn("wedge_density", a["curve"][1])
        self.assertIn("Dw", (self.base / "first" / "report.md").read_text())
        self.film_path.unlink()
        self.wedge_path.unlink()
        r = self.cli("reopen", book_path, "--out", self.base / "copy")
        self.assertEqual(r.returncode, 0, r.stderr)
        for name in ("curve.svg", "session.json", "report.md"):
            self.assertEqual((self.base / "first" / name).read_bytes(),
                             (self.base / "copy" / name).read_bytes())
        book["settings"]["calibration"]["csv"] += "\n"
        book_path.write_text(json.dumps(book))
        self.assertIn("校验失败", self.cli("reopen", book_path).stderr)

    def test_mismatch_and_equal_steps_rejected_before_export(self):
        cases = [(self.wedge.replace("c,.1", "d,.1"), "缺少"),
                 (self.wedge + "d,2\n", "未配对"), (self.wedge + "b,2\n", "重复"),
                 (self.wedge.replace("c,.1", "c,.7"), "重复"),
                 (self.wedge.replace("c,.1", "c,-.1"), "超出")]
        for altered, expected in cases:
            with self.subTest(altered=altered):
                self.wedge_path.write_text(altered)
                r = self.make("--wedge", self.wedge_path, "--incident-logh", "1.5", dest="bad")
                self.assertEqual(r.returncode, 2)
                self.assertIn(expected, r.stderr)
                self.assertFalse((self.base / "bad").exists())

    def test_pairing_controls_required(self):
        for option in (("--wedge", self.wedge_path), ("--incident-logh", "1")):
            r = self.make(*option, dest="unused")
            self.assertEqual(r.returncode, 2)
            self.assertIn("一起", r.stderr)

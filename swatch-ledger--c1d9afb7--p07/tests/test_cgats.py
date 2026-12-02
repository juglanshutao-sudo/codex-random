import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from swatch import load_chart

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "examples/FOGRA39-seven.txt"


class CharacterizationTests(unittest.TestCase):
    def test_real_excerpt_aligns_with_csv(self):
        lab, conditions, source = load_chart(FIXTURE)
        reference, _, _ = load_chart(ROOT / "examples/reference.csv")
        self.assertEqual(lab, reference)
        self.assertEqual(conditions, {"illuminant": "D50", "observer": "2",
                                     "polarization": "none", "backing": "white", "geometry": "45/0"})
        self.assertEqual(source["metadata"]["DESCRIPTOR"], "FOGRA39")
        self.assertEqual(source["sha256"], hashlib.sha256(FIXTURE.read_bytes()).hexdigest())

    def test_cgats_qc_and_incomplete_conditions(self):
        for name, expected in [("press-first-conditions.csv", 1),
                               ("press-retest-conditions.csv", 0),
                               ("press-retest.csv", 2)]:
            with self.subTest(name=name), tempfile.TemporaryDirectory() as tmp:
                output = Path(tmp) / "qc"
                result = subprocess.run([sys.executable, "-B", str(ROOT / "swatch.py"), str(FIXTURE),
                    str(ROOT / "examples" / name), "--tolerance", "2", "--out", str(output)],
                    capture_output=True, text=True)
                self.assertEqual(result.returncode, expected, result.stderr)
                if expected == 2:
                    self.assertIn("conditions", result.stderr)
                    self.assertFalse(output.exists())
                else:
                    report = json.loads((output / "report.json").read_text())
                    self.assertEqual(report["sources"]["reference"]["format"], "ISO28178")
                    self.assertEqual(report["conditions"]["polarization"], "none")

    def test_reject_invalid_structure_and_ambiguous_headers(self):
        original = FIXTURE.read_text()
        for old, new, diagnostic in [
            ("D50, 2 degree", "2 degree", "illuminant"),
            ("D50, 2 degree", "D50, D65, 2 degree", "illuminant"),
            ("geometry 45/0", "geometry 99/99", "geometry"),
            ("white backing", "white backing, fluorescent mode", "fluorescent"),
            ("NUMBER_OF_SETS 7", "NUMBER_OF_SETS 8", "NUMBER_OF_SETS"),
            ("NUMBER_OF_SETS 7", "", "NUMBER_OF_SETS"),
            ("NUMBER_OF_FIELDS 11", "", "NUMBER_OF_FIELDS"),
            ("NUMBER_OF_FIELDS 11", "NUMBER_OF_FIELDS 10", "NUMBER_OF_FIELDS"),
            ("LAB_A LAB_B", "LAB_A LAB_A", "duplicate"),
            ("SAMPLE_ID", "SAMPLE_LOC", "SAMPLE_ID"),
            ("END_DATA\n", "", "END_DATA"),
            ("END_DATA\n", "END_DATA\nBEGIN_DATA\n", "after END_DATA"),
            ("DESCRIPTOR", "OBSERVER 10\nDESCRIPTOR", "OBSERVER"),
        ]:
            with self.subTest(diagnostic=diagnostic), tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / "press.ti3"
                path.write_text(original.replace(old, new))
                with self.assertRaisesRegex(ValueError, diagnostic):
                    load_chart(path)

import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
HEADER = "patch_id,L,a,b,illuminant,observer\n"


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)
        self.ref = self.work / "ref.csv"
        self.sample = self.work / "sample.csv"
        self.out = self.work / "job"
        self.ref.write_text(HEADER + "001,50,0,0,D50,2\n002,50,2.6772,-79.7751,D50,2\n")
        self.sample.write_text(HEADER + "002,50,0,-82.7485,D50,2\n001,50,0,0,D50,2\n")

    def run_qc(self, tolerance="2"):
        return subprocess.run([sys.executable, "-B", str(ROOT / "swatch.py"),
                               str(self.ref), str(self.sample), "--tolerance", tolerance,
                               "--out", str(self.out)], capture_output=True, text=True)

    def test_by_id_unrounded_threshold_and_reopen(self):
        run = self.run_qc("2.04245")
        self.assertEqual(run.returncode, 1, run)
        report = json.loads((self.out / "report.json").read_text())
        self.assertEqual(report["verdict"], "FAIL")
        self.assertEqual(report["summary"]["matched"], 2)
        self.assertEqual(report["conditions"]["observer"], "2")
        with (self.out / "patches.csv").open(newline="") as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual([(r["patch_id"], r["status"]) for r in rows],
                         [("001", "PASS"), ("002", "FAIL")])
        self.assertAlmostEqual(float(rows[1]["delta_e_00"]), 2.04245968, places=7)

    def test_zero_inclusive_threshold(self):
        self.sample.write_bytes(self.ref.read_bytes())
        self.assertEqual(self.run_qc("0").returncode, 0)

    def test_missing_extra_never_pass_at_high_tolerance(self):
        self.sample.write_text(HEADER + "003,50,0,0,D50,2\n")
        self.assertEqual(self.run_qc("999").returncode, 1)
        report = json.loads((self.out / "report.json").read_text())
        self.assertEqual([r["status"] for r in report["patches"]], ["MISSING", "MISSING", "EXTRA"])
        self.assertIsNone(report["summary"]["mean_delta_e_00"])

    def test_invalid_input_diagnostics_and_no_output(self):
        for name, data, token in [
            ("duplicate", HEADER + "x,50,0,0,D50,2\nx,50,1,0,D50,2\n", "duplicate"),
            ("missing column", "patch_id,L,a\nx,50,2\n", "column"),
            ("row width", HEADER + "x,50,1,3,D50,2,other\n", "columns"),
            ("nan", HEADER + "x,NaN,0,0,D50,2\n", "finite"),
            ("missing id", HEADER + ",50,2,0,D50,2\n", "patch_id"),
            ("lightness", HEADER + "x,110,0,0,D50,2\n", "0..100"),
            ("empty", HEADER, "empty"),
            ("incompatible", HEADER + "x,50,1,0,D65,2\n", "conditions"),
            ("mixed", HEADER + "x,50,1,0,D50,2\ny,50,0,0,D65,2\n", "conditions"),
            ("malformed quoting", HEADER + '"wrong,50,1,0,D65,2\n', "CSV")
        ]:
            with self.subTest(name=name):
                self.sample.write_text(data)
                run = self.run_qc()
                self.assertEqual(run.returncode, 2, run)
                self.assertIn(token, run.stderr)
                self.assertFalse(self.out.exists())

    def test_bad_tolerances(self):
        for tolerance in ["nan", "-1", "inf"]:
            with self.subTest(tolerance=tolerance):
                run = self.run_qc(tolerance)
                self.assertEqual(run.returncode, 2)
                self.assertIn("tolerance", run.stderr)

    def test_existing_evidence_preserved(self):
        self.out.mkdir()
        original = self.out / "report.json"
        original.write_bytes(b"earlier proof")
        self.assertEqual(self.run_qc().returncode, 2)
        self.assertEqual(original.read_bytes(), b"earlier proof")

    def test_declared_backing_must_match(self):
        for path, backing in [(self.ref, "white"), (self.sample, "black")]:
            path.write_text(HEADER.rstrip() + ",backing\nx,50,0,0,D50,2," + backing + "\n")
        self.assertEqual(self.run_qc().returncode, 2)
        self.assertFalse(self.out.exists())

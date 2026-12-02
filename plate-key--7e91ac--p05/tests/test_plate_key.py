import csv
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from plate_key import audit, frame_id, report_csv

CONTACT = ROOT / "demo/contact.csv"
SCANS = ROOT / "demo/scans"


class LedgerTests(unittest.TestCase):
    def test_all_contact_rows_and_candidate_paths_conserved(self):
        report = audit(CONTACT, SCANS)
        actual_lines = [c["line"] for r in report["frames"] for c in r["contact"]]
        actual_paths = [s["path"] for r in report["frames"] for s in r["scans"]]
        actual_paths.extend(s["path"] for s in report["exceptions"])
        self.assertCountEqual(actual_lines, range(2, 9))
        self.assertCountEqual(actual_paths, [p.relative_to(SCANS).as_posix() for p in SCANS.rglob("*")
                                           if p.suffix.lower() == ".tif"])
        self.assertEqual(report["ignored_extensions"], {".txt": 1})

    def test_golden_decisions(self):
        report = audit(CONTACT, SCANS)
        actual = {(r["roll"], r["frame"]): (r["issues"], r["selected"]) for r in report["frames"]}
        self.assertEqual(actual, {("N07","8"): ([], "day1/N07__008.tif"),
                                  ("N07","8A"): ([], "day2/N07__08a__v2.TIF"),
                                  ("N07","9"): (["missing_scan"], None),
                                  ("N07","10"): (["duplicate_contact"], None),
                                  ("N08","8"): (["duplicate_version"], None),
                                  ("N08","11"): (["empty_scan"], None),
                                  ("N08","12"): (["orphan_scan"], None)})
        self.assertEqual(report["exceptions"][0]["reason"], "unparsed_name")
        self.assertEqual(report["summary"]["rescanned"], 1)

    def test_csv_roundtrip(self):
        report = audit(CONTACT, SCANS)
        result = io.StringIO()
        report_csv(report, result)
        csv_rows = list(csv.DictReader(result.getvalue().splitlines()))
        self.assertEqual(json.loads(csv_rows[3]["contact_records_json"]), report["frames"][3]["contact"])
        self.assertEqual(csv_rows[-1]["unassigned_path"], "day2/scan-0042.tif")

    def test_invalid_contact_and_custom_rule(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            contact = folder / "key.csv"
            contact.write_text("roll,frame\nA,0a\n")
            (folder / "A").mkdir()
            (folder / "A" / "00A_r03.tif").write_bytes(b"x")
            rule = r"(?P<roll>[^/]+)/(?P<frame>\w+)_r(?P<version>\d+)\.tif"
            report = audit(contact, folder, rule)
            self.assertEqual(report["frames"][0]["selected"], "A/00A_r03.tif")
            contact.write_text("roll,frame\nA,zz\n")
            with self.assertRaisesRegex(ValueError, "line 2"):
                audit(contact, folder, rule)
            with self.assertRaisesRegex(ValueError, "named groups"):
                audit(contact, folder, ".*")

    def test_zero_and_suffix(self):
        self.assertEqual(frame_id("000a"), "0A")
        for bad in ["A", "8AA", "-2", "1-2", "1.5", "８"]:
            with self.assertRaises(ValueError):
                frame_id(bad)

    def test_cli_codes_and_reproducible_report(self):
        result = subprocess.run([sys.executable, str(ROOT/"plate_key.py"), str(CONTACT), str(SCANS),
                                 "--strict"], capture_output=True)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, (ROOT/"evidence/report.json").read_bytes())
        result = subprocess.run([sys.executable, str(ROOT/"plate_key.py"), str(SCANS), str(CONTACT)],
                                capture_output=True)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, b"")

    @unittest.skipUnless(hasattr(os, "symlink"), "symlinks unavailable")
    def test_symlink_loop_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / "cycle").symlink_to(folder, target_is_directory=True)
            report = audit(CONTACT, folder)
            self.assertEqual(report["exceptions"], [{"path": "cycle", "reason": "symlink_directory"}])
            self.assertEqual(report["summary"]["scan_candidates"], 0)


if __name__ == "__main__":
    unittest.main()

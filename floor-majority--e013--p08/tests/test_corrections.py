import csv
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "examples/dme117-marks.csv"
ROSTER = ROOT / "examples/dme117-roster.csv"
TRAINING = ROOT / "examples/dme117-training-revision.csv"


def compare(old, new, roster=ROSTER):
    return subprocess.run([sys.executable, "-B", str(ROOT / "skating.py"), str(roster), str(old),
                           "--compare", str(new), "--format", "json"], capture_output=True, text=True)


class Corrections(unittest.TestCase):
    def test_reviewers_legal_swap(self):
        left, right = BASE.read_bytes(), TRAINING.read_bytes()
        out = compare(BASE, TRAINING)
        self.assertEqual(out.returncode, 0, out.stderr)
        report = json.loads(out.stdout)
        self.assertEqual(report["before"]["sha256"], hashlib.sha256(left).hexdigest())
        self.assertEqual(report["after"]["sha256"], hashlib.sha256(right).hexdigest())
        self.assertEqual(report["changes"], [{"judge": "B", "bib": "222", "before": 2, "after": 3},
                                             {"judge": "B", "bib": "237", "before": 3, "after": 2}])
        self.assertEqual([(r["bib"], r["before"]["mark"], r["after"]["mark"])
                          for r in report["placement_changes"]], [("237", 3, 2), ("366", 2, 3)])
        decision = report["first_decision_change"]
        self.assertEqual((decision["step"], decision["before"]["threshold"]), (2, 2))
        self.assertEqual(decision["after"]["tallies"]["237"], {"count": 6, "sum": 9})
        self.assertEqual((left, right), (BASE.read_bytes(), TRAINING.read_bytes()))

    def test_permuted_file_has_no_changed_votes(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "different.csv"
            with BASE.open() as f:
                rows = list(csv.reader(f))
            with path.open("w", newline="") as f:
                writer = csv.writer(f)
                for row in [rows[0], *reversed(rows[1:])]:
                    writer.writerow([row[0], *reversed(row[1:])])
            report = json.loads(compare(BASE, path).stdout)
        self.assertNotEqual(report["before"]["sha256"], report["after"]["sha256"])
        self.assertEqual(report["changes"], [])
        self.assertEqual(report["changed_thresholds"], [])
        self.assertIsNone(report["first_decision_change"])
        self.assertIsNone(report["first_tally_change"])

    def test_tally_only_change(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "revision.csv"
            path.write_text(BASE.read_text().replace("161,4,6,", "161,6,6,").replace("211,6,4,", "211,4,4,"))
            report = json.loads(compare(BASE, path).stdout)
        self.assertEqual(report["placement_changes"], [])
        self.assertIsNotNone(report["first_tally_change"])
        self.assertIsNone(report["first_decision_change"])

    def test_bad_revision_fails_without_partial_report(self):
        examples = ROOT / "examples"
        out = compare(examples / "dsa34-marks.csv", examples / "invalid-duplicate.csv",
                      examples / "dsa34-roster.csv")
        self.assertEqual((out.returncode, out.stdout), (2, ""))
        self.assertIn("裁判 A 重复", out.stderr)

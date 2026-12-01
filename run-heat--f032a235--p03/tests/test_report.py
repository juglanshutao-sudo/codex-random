import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class Report(unittest.TestCase):
    def test_report_exposes_primary_paired_verdict_and_all_controls(self):
        report = subprocess.run([sys.executable, "-B", "report.py", "results/grid.csv"],
                                cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(report.returncode, 0, report.stderr)
        for word in ("drift", "uniform", "monotone", "roundrobin", "heat", "overlap", "cold", "5%"):
            self.assertIn(word, report.stdout)

"""Protocol, CSV reader and equivalent-policy regression checks."""
import csv
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from dispatch import workload
from run import reduce_results
from test_dispatch import run_trace

BASE = Path(__file__).resolve().parent


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        with (BASE / "evidence/replicates.csv").open(newline="") as f:
            self.rows = list(csv.reader(f))
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name)

    def save(self, rows):
        with (self.path / "replicates.csv").open("w", newline="") as f:
            csv.writer(f).writerows(rows)

    def test_whole_column_change_through_cli(self):
        for row in self.rows[1:]:
            row[1] = "3"
        self.save(self.rows)
        result = subprocess.run([sys.executable, "-B", str(BASE / "run.py"), "summarize", str(self.path)],
                                capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("line 2: servers", result.stderr)
        self.assertEqual(result.stdout, "")

    def test_reject_bad_protocol_or_measurement(self):
        for col, val, expected in [(0, "9000", "seed"), (1, "1", "servers"), (2, ".5", "rho"),
                                  (3, "-1", "period"), (4, "fake", "policy"), (5, "1", "n"),
                                  (6, "nan", "mean_wait"), (6, "broken", "mean_wait"),
                                  (7, "-1", "p95_wait"), (7, "inf", "p95_wait")]:
            with self.subTest(col=col, val=val):
                rows = [r[:] for r in self.rows]
                rows[1][col] = val
                self.save(rows)
                with self.assertRaisesRegex(ValueError, f"line 2: {expected}"):
                    reduce_results(self.path)

    def test_duplicate_missing_extra_column_and_header(self):
        for rows, message in [(self.rows + [self.rows[1]], "duplicate"),
                              (self.rows[:-1], "missing"),
                              ([self.rows[0], self.rows[1] + ["x"], *self.rows[2:]], "columns"),
                              ([["wrong"], *self.rows[1:]], "header")]:
            with self.subTest(message=message):
                self.save(rows)
                with self.assertRaisesRegex(ValueError, message):
                    reduce_results(self.path)

    def test_two_server_strategies_have_identical_routes(self):
        jobs = workload(67, 2, .92, 200)
        _, all_rows = run_trace(jobs, 2, 2.8, "global")
        _, two_rows = run_trace(jobs, 2, 2.8, "two")
        for a, b in zip(all_rows, two_rows):
            self.assertEqual({k: v for k, v in a.items() if k != "policy"},
                             {k: v for k, v in b.items() if k != "policy"})

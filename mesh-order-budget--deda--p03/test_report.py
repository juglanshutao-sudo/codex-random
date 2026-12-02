"""Mutate the frozen full-run table and exercise the public report command."""
import csv
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent


class ReportContract(unittest.TestCase):
    def test_frozen_run(self):
        run = subprocess.run([sys.executable, "-B", HERE / "report.py", HERE / "evidence/full"],
                             check=True, capture_output=True, text=True)
        self.assertEqual(run.stdout, (HERE / "evidence/results.md").read_text())

    def test_refuse_mutations(self):
        with (HERE / "evidence/full/metrics.csv").open() as f:
            original = list(csv.DictReader(f))
        for mutation in ("shape", "seed", "method", "label", "graph", "duplicate", "missing"):
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as tmp:
                rows = [r.copy() for r in original]
                if mutation in ("shape", "seed"):
                    old, new = ("10x10x10", "7x7") if mutation == "shape" else ("71", "999")
                    for row in rows:
                        if row[mutation] == old:
                            row[mutation] = new
                elif mutation == "duplicate":
                    rows.append(rows[5])
                elif mutation == "missing":
                    rows.pop(5)
                else:
                    rows[5][mutation] = "unexpected"
                with (Path(tmp) / "metrics.csv").open("w") as f:
                    writer = csv.DictWriter(f, fieldnames=rows[0])
                    writer.writeheader()
                    writer.writerows(rows)
                run = subprocess.run([sys.executable, "-B", HERE / "report.py", tmp],
                                     capture_output=True, text=True)
                self.assertNotEqual(run.returncode, 0)
                self.assertIn("registered row", run.stderr)
                self.assertEqual(run.stdout, "")


if __name__ == "__main__":
    unittest.main(verbosity=2)

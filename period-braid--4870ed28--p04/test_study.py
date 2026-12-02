import csv
import gzip
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


PROJECT = Path(__file__).resolve().parent


class StudyTests(unittest.TestCase):
    def invoke(self, *args):
        return subprocess.run([sys.executable, "-B", str(PROJECT/"run.py"), *map(str, args)],
                              text=True, capture_output=True)

    def test_schedule_json(self):
        proc = self.invoke("schedule", "--treatments", 5, "--design", "williams")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        obj = json.loads(proc.stdout)
        self.assertEqual(len(obj["sequences"]), 10)
        self.assertTrue(obj["predecessor_balanced"])

    def test_reproducibility_and_dropout(self):
        with tempfile.TemporaryDirectory() as tmp:
            a, b = [Path(tmp)/name for name in ("a", "b")]
            for dest in (a, b):
                proc = self.invoke("study", "--out", dest, "--repeats", 2, "--risks", "0", "1")
                self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(sorted(p.name for p in a.iterdir()), sorted(p.name for p in b.iterdir()))
            for p in a.iterdir():
                self.assertEqual(p.read_bytes(), (b/p.name).read_bytes(), p.name)
            with gzip.open(a/"observations.csv.gz", "rt") as f:
                obs = list(csv.DictReader(f))
            for row in obs:
                if float(row["risk"]) == 1:
                    self.assertEqual(row["observed"] == "1", row["period"] == "1")
                if row["observed"] == "0":
                    self.assertEqual(row["y_spike"], "")
            with (a/"summary.csv").open() as f:
                summary = list(csv.DictReader(f))
            lost = [r for r in summary if float(r["risk"]) == 1]
            self.assertEqual(len(lost), 16)
            self.assertTrue(all(r["estimable"] == "0" and r["rmse"] == "" for r in lost))
            self.assertNotEqual(self.invoke("study", "--out", a).returncode, 0)

    def test_bad_args(self):
        for args in (("schedule", "--treatments", "1"), ("study", "--out", "x", "--risks", "nan")):
            self.assertNotEqual(self.invoke(*args).returncode, 0)


if __name__ == "__main__":
    unittest.main()

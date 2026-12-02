import csv
import json
import gzip
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent


class StudyTest(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run([sys.executable, str(ROOT / "compass.py"), *args],
                              capture_output=True, text=True)

    def test_one_pixel_has_no_relative_error_denominator(self):
        run = self.run_cli("field", "--width", "1", "--height", "1", "--source", "0,0")
        self.assertEqual(run.returncode, 0, run.stderr)
        result = json.loads(run.stdout)
        for row in result:
            self.assertEqual(row["non_sources"], 0)
            self.assertIsNone(row["max_abs_rel"])

    def test_source_outside_grid(self):
        run = self.run_cli("field", "--width", "2", "--height", "1", "--source", "2,0")
        self.assertNotEqual(run.returncode, 0)
        self.assertIn("outside grid", run.stderr)

    def test_field_checks_all_points_and_reports_threshold_flips(self):
        run = self.run_cli("field", "--width", "7", "--height", "4", "--source", "0,0")
        self.assertEqual(run.returncode, 0, run.stderr)
        row = json.loads(run.stdout)[-1]
        self.assertEqual(row["mask"], "5-7-11")
        self.assertGreater(row["threshold_flips"], 0)
        self.assertEqual(row["path_mismatches"], 0)
        self.assertLess(row["max_abs_rel"], 0.02)

    def test_study_outputs_match_raw_counts_and_preserve_existing_output(self):
        with tempfile.TemporaryDirectory() as temp:
            dest = Path(temp) / "out"
            args = ("study", "--sizes", "7", "--out", str(dest))
            run = self.run_cli(*args)
            self.assertEqual(run.returncode, 0, run.stderr)
            data = json.loads((dest / "summary.json").read_text())
            self.assertEqual(len(data), 16)
            with gzip.open(dest / "pixels.csv.gz", "rt") as raw:
                rows = list(csv.DictReader(raw))
            self.assertEqual(len(rows), 7*7*16)
            self.assertEqual(sum(r["relation"] == "switch" for r in rows),
                             sum(r["switches"] for r in data))
            self.assertTrue(all(r["certified_errors"] == 0 for r in data))
            original = (dest / "summary.json").read_bytes()
            self.assertNotEqual(self.run_cli(*args).returncode, 0)
            self.assertEqual((dest / "summary.json").read_bytes(), original)


class EuclideanTies(unittest.TestCase):
    def test_different_angles_can_resolve_an_exact_tie(self):
        from study import evaluate
        rows = evaluate(8, 6, [(7, 1), (5, 5)])
        for row in rows:
            self.assertEqual(row["euclidean_ties"], sum(row[k] for k in (
                "preserved_ties", "narrowed_ties", "expanded_ties", "changed_ties")))
        knight = next(row for row in rows if row["mask"] == "5-7-11")
        self.assertGreater(knight["narrowed_ties"], 0)
        self.assertEqual(knight["assignment_witness"]["narrowed-tie"],
                         {"x": 0, "y": 0, "oracle": (0, 1), "mask": (1,)})


if __name__ == "__main__":
    unittest.main()

import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]

class ReportingTests(unittest.TestCase):
    def launch(self, out, *args):
        return subprocess.run([sys.executable, "-B", str(ROOT/"calibridge.py"), "run",
                               "--out", str(out), "--sizes", "4", "--test-size", "4", *args],
                              capture_output=True, text=True)

    def test_two_repeats_report_the_mean_without_normal_interval(self):
        with tempfile.TemporaryDirectory() as scratch:
            out = Path(scratch)/"two"
            result = self.launch(out, "--seeds", "2")
            self.assertEqual(result.returncode, 0, result.stderr)
            with (out/"contrasts.csv").open() as stream:
                row = next(csv.DictReader(stream))
            self.assertEqual((row["lo"], row["hi"]), ("",""))
            self.assertIn("insufficient", result.stdout)

    def test_seed_offset_is_in_design_and_raw_trials(self):
        with tempfile.TemporaryDirectory() as scratch:
            out = Path(scratch)/"offset"
            result = self.launch(out, "--seeds", "2", "--seed-start", "4100")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads((out/"design.json").read_text())["seeds"],[4100,4101])
            with (out/"trials.csv").open() as stream:
                self.assertEqual({int(r["seed"]) for r in csv.DictReader(stream)}, {4100,4101})

import csv
import subprocess
import sys
import tempfile
import unittest
from decimal import Decimal as D
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT / "examples"


def read_csv(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


class ReplayTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.output = Path(self.temp.name) / "audit"

    def run_cli(self, *extra, expected=0):
        args = ["--readings", str(EX / "readings.csv"), "--published", str(EX / "published.csv"),
                "--revised", str(EX / "revised.csv"), "--out", str(self.output), *map(str, extra)]
        proc = subprocess.run([sys.executable, str(ROOT / "well_datum.py"), *args],
                              capture_output=True, text=True)
        self.assertEqual(proc.returncode, expected, proc.stderr)
        return proc

    def report(self, *extra):
        self.run_cli(*extra)
        return {row["observation"]: row for row in read_csv(self.output / "audit.csv")}

    def test_effective_time_point_and_release(self):
        result = self.report()
        self.assertEqual(D(result["O01"]["old_elevation_m"]), D("95.4"))
        self.assertEqual(D(result["O01"]["delta_m"]), D(".1"))
        self.assertEqual(result["O02"]["new_entry"], "A2")
        self.assertEqual(D(result["O02"]["delta_m"]), 0)
        self.assertEqual(D(result["O03"]["new_elevation_m"]), 100)
        self.assertEqual(result["O03"]["later_prospective_entry"], "A4")
        self.assertEqual(D(result["O04"]["delta_m"]), D("-.2"))
        self.assertEqual(result["O06"]["status"], "review")
        batches = read_csv(self.output / "affected.csv")
        self.assertEqual([(r["observation"],r["release"]) for r in batches],
                         [("O01","2024-Q2"),("O04","2025-Q1")])

    def test_published_figure(self):
        result = self.report()
        self.assertEqual(D(result["F1A"]["new_depth_lsd_m"]), D("4.0") * D(".3048"))
        self.assertEqual(D(result["F1B"]["new_depth_lsd_m"]), D("6.4") * D(".3048"))

    def test_explicit_local_datum_tie(self):
        result = self.report("--transforms", EX / "transforms.csv")
        row = result["O05"]
        self.assertEqual(row["transform_entry"], "T1")
        self.assertEqual(D(row["delta_m"]), D(".1"))

    def test_unknown_datum_preserves_native_values(self):
        row = self.report()["O05"]
        self.assertEqual(row["status"], "review")
        self.assertEqual(row["delta_m"], "")
        self.assertEqual(D(row["new_elevation_m"]), D("72.7"))
        self.assertIn("datum", row["reason"])

    def test_existing_delivery_protected(self):
        self.output.mkdir()
        sentinel = self.output / "audit.csv"
        sentinel.write_text("previous", encoding="utf-8")
        self.run_cli(expected=2)
        self.assertEqual(sentinel.read_text(), "previous")

if __name__ == "__main__":
    unittest.main()

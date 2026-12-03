"""P07-1: exercise the reviewer's public CSV-to-report reproduction."""
import csv
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from spectrum import DATA


class ThresholdBoundary(unittest.TestCase):
    def test_on_inside_and_outside_decimal_boundary(self):
        with tempfile.TemporaryDirectory() as directory:
            dest = Path(directory)
            with (DATA / "ndbc_46042_2005_spectra.csv").open() as source:
                header = next(csv.reader(source))
            with (dest / "waves.csv").open("w", newline="") as f:
                writer = csv.writer(f)
                writer.writerow(header)
                for minute in range(5):
                    writer.writerow(["X", f"2005-01-01T00:0{minute}:00Z",
                                     *[50 if float(freq)==.0325 else 0 for freq in header[2:]]])
            with (dest / "bulk.csv").open("w", newline="") as f:
                writer = csv.writer(f)
                writer.writerow(["station","utc","WVHT_m","DPD_s","APD_s"])
                for minute, value in enumerate(["2.02","1.98","2.0199999999999996","2.0200000000000005","1.9799999999999998"]):
                    writer.writerow(["X",f"2005-01-01T00:0{minute}:00Z",value,1/.0325,1/.0325])
            proc = subprocess.run([sys.executable, str(DATA.parent/"spectrum.py"), "--spectra", str(dest/"waves.csv"),
                                   "--bulk", str(dest/"bulk.csv"), "--out", str(dest/"report")], capture_output=True, text=True)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            with (dest/"report/observations.csv").open() as f:
                rows = list(csv.DictReader(f))
            self.assertEqual([r["status"] for r in rows], ["within"]*3 + ["exceeds"]*2)
            self.assertEqual(float(rows[0]["dH_m"]), 2.0-2.02)
            with (dest/"report/exceptions.csv").open() as f:
                self.assertEqual([r["issues"] for r in csv.DictReader(f)], ["OVER_dH_m"]*2)

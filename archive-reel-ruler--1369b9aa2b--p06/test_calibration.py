import csv
import io
import itertools
import math
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from ruler import calibration, catalog, verify, REF_FIELDS

EX = Path(__file__).resolve().parent / "examples"


def sheet(row):
    buffer = io.StringIO(newline="")
    writer = csv.DictWriter(buffer, fieldnames=REF_FIELDS)
    writer.writeheader()
    writer.writerow(row)
    buffer.seek(0)
    return buffer


class CalibrationTests(unittest.TestCase):
    def setUp(self):
        with (EX/"known-reels.csv").open(newline="", encoding="utf-8") as f:
            self.sample = next(csv.DictReader(f))

    def bounds(self, row):
        ref = calibration(sheet(row))[row["reference_id"]]
        return float(ref["pitch_lo_um"]), float(ref["pitch_hi_um"])

    def test_all_reference_corners_and_tight_endpoints(self):
        row = self.sample
        corners = []
        for p, c, feet in itertools.product((118.6,119.2), (50.6,51.0), (199.5,200.5)):
            # Work in SI metres with cross-sectional ring area instead of production units.
            area_m2 = math.pi*((p/2000)**2-(c/2000)**2)
            corners.append(1e6*area_m2/(feet*0.3048))
        lo, hi = self.bounds(row)
        self.assertLessEqual(lo,min(corners))
        self.assertGreaterEqual(hi,max(corners))
        self.assertAlmostEqual(lo, min(corners),delta=0.000001)
        self.assertAlmostEqual(hi, max(corners),delta=0.000001)

    def test_unit_conversion(self):
        row = dict(self.sample, unit="in", length_unit="m")
        for key in ["pack_lo", "pack_hi", "core_lo", "core_hi"]:
            row[key] = str(float(row[key])/25.4)
        for key in ["length_lo", "length_hi"]:
            row[key] = str(float(row[key])*0.3048)
        self.assertEqual(self.bounds(self.sample), self.bounds(row))

    def test_calibration_constraints(self):
        for change in [dict(length_lo="0"), dict(length_hi="1"), dict(length_unit="cm"),
                       dict(core_hi="119"), dict(source=""), dict(scope="")]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.bounds(dict(self.sample, **change))

    def test_provenance_and_multispeed(self):
        refs = calibration(sheet(self.sample))
        base = (EX/"linked-bench.csv").read_text(encoding="utf-8")
        rows = list(csv.DictReader(io.StringIO(catalog(io.StringIO(base),refs))))
        self.assertEqual([r["scenario_fps"] for r in rows], ["18","24"])
        self.assertIn(self.sample["source"], rows[0]["basis"])
        self.assertIn("199.5–200.5 ft", rows[0]["basis"])
        self.assertEqual((rows[1]["ft_lo"], rows[1]["ft_hi"]), ("301.8","315.5"))
        with self.assertRaises(ValueError):
            catalog(io.StringIO(base.replace("7242-bench-A","other")), refs)
        altered = calibration(sheet(dict(self.sample, length_hi="201")))
        with (EX/"linked-catalog.csv").open(encoding="utf-8",newline="") as printed:
            with self.assertRaises(ValueError):
                verify(printed, io.StringIO(base), altered)

    def test_cli_full_replay(self):
        with TemporaryDirectory() as temp:
            out = Path(temp)/"output.csv"
            cmd = [sys.executable, str(EX.parent/"ruler.py")]
            ref_path = str(EX/"known-reels.csv")
            for args, checked in [
                (["--calibrate", ref_path], "calibration.csv"),
                ([str(EX/"linked-bench.csv"), "--references", ref_path], "linked-catalog.csv")]:
                subprocess.run(cmd+args+["-o",str(out)],check=True)
                self.assertEqual(out.read_bytes(), (EX/checked).read_bytes())
            subprocess.run(cmd+["--verify", str(out), "--against", str(EX/"linked-bench.csv"),
                                "--references", ref_path],check=True,capture_output=True)

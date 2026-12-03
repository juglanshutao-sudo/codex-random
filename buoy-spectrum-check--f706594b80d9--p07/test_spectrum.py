import csv
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

from spectrum import DATA, measure, moments, nearest, read_data, reconcile, station_time

ROOT = Path(__file__).resolve().parent
KEY = {"station": "46042", "utc": "2023-01-01T00:00:00Z"}


class Moments(unittest.TestCase):
    def test_single_bin(self):
        out, issues, energy = moments([(.1,.01)], [25.])
        self.assertEqual(issues, [])
        self.assertEqual(energy, [.25])
        self.assertEqual(out["Hm0_m"], 2)
        self.assertAlmostEqual(out["Tm02_s"], 10)
        self.assertEqual(out["Tp_s"], 10)

    def test_density_peak_differs_from_energy_peak(self):
        out, _, energy = moments([(.05, .005), (.4, .02)], [4, 3])
        self.assertEqual(energy, [.02,.06])
        self.assertAlmostEqual(out["m0_m2"], .08)
        self.assertAlmostEqual(out["m2_m2_Hz2"], .00965)
        self.assertAlmostEqual(out["Tm02_s"], math.sqrt(.08/.00965))
        self.assertEqual(out["Tp_s"], 20)

    def test_ambiguous_and_missing(self):
        out, issues, _ = moments([(.05,.005),(.1,.01)], [2,2])
        self.assertEqual(issues, ["TIED_PEAK"])
        self.assertEqual(out["peak_centers_Hz"], "0.05|0.1")
        self.assertNotIn("Tp_s", out)
        out, issues, _ = moments([(.05,.005),(.1,.01)], [0,0])
        self.assertEqual(out["Hm0_m"], 0)
        self.assertNotIn("Tm02_s", out)
        self.assertEqual(issues, ["ZERO_ENERGY"])
        out, issues, _ = moments([(.05,.005),(.1,.01)], [2,None])
        self.assertEqual(out["valid_bands"], 1)
        self.assertEqual(out["missing_Hz"], "0.1")
        self.assertNotIn("Hm0_m", out)
        self.assertEqual(issues, ["INCOMPLETE_SPECTRUM"])

    def test_field_specific_fill(self):
        self.assertEqual(measure("99", 999), 99)
        for raw in ("999.0", "MM", "NaN", "Inf", "-2", ""):
            self.assertIsNone(measure(raw, 999))
        self.assertIsNone(measure("99.0", 99))


class Matching(unittest.TestCase):
    def test_equidistant_and_tolerance(self):
        from datetime import timedelta
        _, dt = station_time(KEY)
        b = dt+timedelta(seconds=10)
        a = dt-timedelta(seconds=10)
        self.assertEqual(nearest([a,b],dt,10), [a,b])
        self.assertEqual(nearest([a,b],dt,9), [])
        self.assertEqual(nearest([a,dt,b],dt,0), [dt])

    def test_same_station_partial_reference(self):
        _, dt = station_time(KEY)
        product = {"WVHT_m":2, "DPD_s":None, "APD_s":10.0}
        rows, _ = reconcile([(.1,.01)], {("A",dt):[25], ("B",dt):[25]},
                            {"A":{dt:product}}, 0, (0,.05,.1))
        self.assertEqual(rows[0]["issues"], "MISSING_DPD_s")
        self.assertEqual(rows[0]["dH_m"], 0)
        self.assertEqual(rows[1]["issues"], "NO_MATCH")

    def test_utc_normalization(self):
        self.assertEqual(station_time(KEY),station_time(dict(KEY, utc="2022-12-31T19:00:00-05:00")))
        with self.assertRaises(ValueError):
            station_time(dict(KEY, utc="2023-01-01T00:00:00"))

    def test_unsupported_grid(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/"bad.csv"
            path.write_text("station,utc,0.1\n46042,2023-01-01T00:00:00Z,2\n")
            with self.assertRaisesRegex(ValueError, "unsupported grid"):
                read_data(path, DATA/"ndbc_46042_2005_stdmet.csv")


class AuditCLI(unittest.TestCase):
    def run_audit(self, year, tolerance, out):
        return subprocess.run([sys.executable, str(ROOT/"spectrum.py"), "--spectra", str(DATA/f"ndbc_46042_{year}_spectra.csv"),
                               "--bulk", str(DATA/f"ndbc_46042_{year}_stdmet.csv"), "--time-seconds", str(tolerance),
                               "--out", str(out)], text=True, capture_output=True)

    def test_offline_record_and_reference_limits(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)/"report"
            result = self.run_audit(2005,0,out)
            self.assertEqual(result.returncode, 0, result.stderr)
            with (out/"observations.csv").open() as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 45)
            self.assertTrue(all(r["spectrum_utc"] == r["bulk_utc"] for r in rows))
            for col, limit in [("dH_m",.00704),("dTp_s",.00482),("dTm02_s",.264)]:
                self.assertLess(max(abs(float(r[col])) for r in rows), limit)
            self.assertEqual(sum(r["status"]=="exceeds" for r in rows), 2)
            self.assertEqual(len(ET.parse(out/"energy.svg").findall(".//{*}rect/{*}title")),46)
            self.assertEqual(self.run_audit(2005,0,out).returncode, 0)
            self.assertEqual(self.run_audit(2023,0,out).returncode, 2)
            self.assertEqual(json.loads((out/"summary.json").read_text())["spectra"], 45)

    def test_offset_snapshot(self):
        with tempfile.TemporaryDirectory() as d:
            exact = Path(d)/"exact"
            self.assertEqual(self.run_audit(2023,0,exact).returncode, 0)
            self.assertEqual(json.loads((exact/"summary.json").read_text())["matched"], 0)
            nearby = Path(d)/"nearby"
            self.assertEqual(self.run_audit(2023,2400,nearby).returncode, 0)
            with (nearby/"observations.csv").open() as f:
                rows = list(csv.DictReader(f))
            offsets = [float(r["bulk_minus_spectrum_s"]) for r in rows]
            self.assertEqual(offsets, [2400,2400]+[-1200]*10)
            self.assertEqual([r["uses_of_bulk"] for r in rows].count("2"),2)

    def test_invalid_tolerance(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/"report"
            self.assertEqual(self.run_audit(2005,"NaN",path).returncode,2)
            self.assertFalse(path.exists())


if __name__ == "__main__":
    unittest.main()

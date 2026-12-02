"""Exercise the public CLI, read back both exports, and compare independent values."""
import csv
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from scipy.io import netcdf_file


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"


def cli(*args, check=True):
    proc = subprocess.run([sys.executable, str(ROOT / "cf_lens.py"), *map(str, args)],
                          capture_output=True, text=True, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    if check and proc.returncode:
        raise AssertionError(proc.stderr)
    return proc


def read(path):
    summary = json.loads((path / "summary.json").read_text())
    with (path / "samples.csv").open(newline="") as stream:
        return summary, list(csv.DictReader(stream))


def small_grid(path):
    with netcdf_file(path, "w", version=2) as ds:
        ds.createDimension("time", 2)
        ds.createDimension("station", 4)
        for dim, values, units in (("time", [0, 6], "hours since 2000-01-01"),
                                   ("station", [101, 102, 103, 104], "1")):
            axis = ds.createVariable(dim, "i", (dim,))
            axis.units = units
            axis[:] = values
        var = ds.createVariable("temperature", "h", ("time", "station"))
        var.units = "degree_C"
        var._FillValue = np.int16(-32000)
        var.missing_value = np.array([-31000, 31000], dtype="i2")
        var.valid_range = np.array([0, 40], dtype="i2")
        var.scale_factor = np.float32(-0.5)
        var.add_offset = np.float32(12)
        var[:] = [[-32000, -31000, 31000, -1], [0, 20, 40, 41]]


class Acceptance(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.dir = Path(self.temp.name)

    def test_upstream_temperature_decoder(self):
        file = DATA / "example_2.nc"
        out = self.dir / "report"
        info = json.loads(cli("list", file).stdout)
        self.assertEqual(info["Temperature"]["shape"], [15])
        cli("audit", file, "Temperature", "--out", out, "--per-status", 20, "--point", 3)
        summary, rows = read(out)
        with netcdf_file(file, mmap=False, maskandscale=True) as ds:
            expected = ds.variables["Temperature"][:]
        self.assertEqual(summary["counts"]["valid"], 14)
        self.assertEqual(summary["counts"]["fill"], 1)
        self.assertEqual(rows[3]["stored"], "9999")
        self.assertEqual(rows[3]["selection"], "requested")
        for i, row in enumerate(rows):
            self.assertEqual(json.loads(row["index"]), [i])
            self.assertEqual(row["physical"] == "", bool(expected.mask[i]))
            self.assertEqual(row["sha256"], hashlib.sha256(file.read_bytes()).hexdigest())
            if not expected.mask[i]:
                self.assertAlmostEqual(float(row["physical"]), expected[i], delta=1e-5)

    def test_original_domain_and_negative_scale(self):
        file = self.dir / "grid.nc"
        small_grid(file)
        reports = []
        for size in (1, 3, 100):
            out = self.dir / f"report-{size}"
            cli("audit", file, "temperature", "--out", out, "--per-status", 9,
                "--chunk-size", size, "--point", "1,1")
            reports.append(read(out))
        self.assertEqual(reports[0], reports[1])
        self.assertEqual(reports[1], reports[2])
        summary, rows = reports[0]
        self.assertEqual(summary["physical_range"], [-8, 12])
        self.assertEqual([r["status"] for r in rows],
                         ["fill", "missing", "missing", "below", "valid", "valid", "valid", "above"])
        self.assertEqual([r["physical"] for r in rows], ["", "", "", "", "12.0", "2.0", "-8.0", ""])
        target = rows[5]
        self.assertEqual(json.loads(target["index"]), [1, 1])
        self.assertEqual(target["selection"], "requested")
        self.assertEqual(json.loads(target["coordinates"])["station"]["value"], 102)
        with netcdf_file(file, mmap=False, maskandscale=True) as ds:
            baseline = ds.variables["temperature"][:]
        self.assertFalse(bool(np.ma.getmaskarray(baseline)[0, 3]))
        self.assertEqual(float(baseline[0, 3]), 12.5)

    def test_exact_equality(self):
        out = self.dir / "near"
        cli("audit", DATA / "example_3_maskedvals.nc", "var1_fillval0", "--out", out, "--per-status", 4)
        _, rows = read(out)
        self.assertEqual([r["status"] for r in rows], ["valid", "fill", "valid"])
        self.assertGreater(float(rows[0]["physical"]), 0)

    def test_bad_request_preserves_outputs(self):
        file = DATA / "example_2.nc"
        out = self.dir / "blocked"
        self.assertNotEqual(cli("audit", file, "Temperature", "--out", out, "--point", 15, check=False).returncode, 0)
        self.assertFalse(out.exists())
        out.mkdir()
        keep = out / "keep"
        keep.write_text("existing")
        self.assertNotEqual(cli("audit", file, "Temperature", "--out", out, check=False).returncode, 0)
        self.assertEqual(keep.read_text(), "existing")


if __name__ == "__main__":
    unittest.main(verbosity=2)

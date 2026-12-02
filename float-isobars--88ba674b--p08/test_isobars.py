import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from scipy.io import netcdf_file

from isobars import Series, compare

A, B = sorted(Path("samples").glob("*.nc"))


def run(a=A, b=B, levels=(1, 10, 100, 500, 2000), params=("TEMP", "PSAL"), qc="1", gap=20, indices=None):
    return compare(a, b, list(levels), list(params), qc, gap, indices)


def build(points, qc="1"):
    return Series(points, qc, "f8")


class PressureTests(unittest.TestCase):
    def test_three_point_oracle(self):
        pts = [(19, 41, "1", "1"), (9, 21, "1", "1"), (4, 11, "1", "1")]
        series = build(pts)
        for target in [4, 5, 7, 9, 12, 16, 19]:
            result = series.sample(target, 10)
            self.assertEqual(result["value"], target * 2 + 3)
        self.assertEqual([g[0]["level"] for g in series.sample(12, 10)["nodes"]], [1, 0])
        self.assertEqual(series.sample(12, 9.99)["status"], "gap_too_wide")
        self.assertEqual(series.sample(3, 100)["status"], "outside_range")
        self.assertEqual(series.sample(20, 100)["status"], "outside_range")

    def test_qc_and_fill_form_barriers(self):
        for middle, reason in [
                ((10, 15, "4", "1"), "qc_rejected"), ((10, 15, "1", "4"), "qc_rejected"),
                ((10, None, "1", "1"), "missing_parameter"),
                ((None, 15, "1", "1"), "missing_pressure_between")]:
            series = build([(5, 8, "1", "1"), middle, (15, 18, "1", "1")])
            self.assertEqual(series.sample(9, 100)["status"], reason)
            self.assertEqual(series.sample(11, 100)["status"], reason)
        self.assertEqual(build([(None, None, "", "")]).sample(1, 2)["status"], "no_pressure")

    def test_duplicate_pressure(self):
        points = [(1, 2, "1", "1"), (1, 3, "1", "1"), (5, 6, "1", "1")]
        for target in [1, 3]:
            self.assertEqual(build(points).sample(target, 6)["status"], "pressure_conflict")
        points[1] = points[0]
        self.assertEqual(build(points).sample(3, 6)["value"], 4)
        self.assertEqual(len(build(points).sample(3, 6)["nodes"][0]), 2)


class FileTests(unittest.TestCase):
    def mutate(self, src, changes):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        dest = Path(temp.name) / src.name
        shutil.copyfile(src, dest)
        with netcdf_file(dest, mode="a", mmap=False) as ds:
            changes(ds.variables)
        return dest

    def test_real_source_witnesses(self):
        result = run()
        self.assertEqual([(p["before"], p["after"]) for p in result["pairs"]], [(0, 0), (1, 1)])
        self.assertEqual([info["mode"] for info in result["profiles"][0]], ["D", "R"])
        for pair in result["pairs"]:
            for row in pair["rows"]:
                expected = []
                for side, path in zip(("before", "after"), (A, B)):
                    profile = pair[side]
                    obs = row[side]
                    with netcdf_file(path, mmap=False) as ds:
                        suffix = ("_ADJUSTED", "")[profile]
                        name = row["parameter"] + suffix
                        for group in obs["nodes"]:
                            for node in group:
                                idx = (profile, node["level"])
                                self.assertEqual(node["p"], float(ds.variables["PRES" + suffix][idx]))
                                self.assertEqual(node["v"], float(ds.variables[name][idx]))
                                self.assertEqual(node["pq"], ds.variables["PRES" + suffix + "_QC"][idx].decode())
                                self.assertEqual(node["vq"], ds.variables[name + "_QC"][idx].decode())
                        if obs["value"] is not None:
                            p, v = (ds.variables[k][profile].astype(float) for k in ("PRES" + suffix, name))
                            good = ((ds.variables[name + "_QC"][profile] == b"1") &
                                    (ds.variables["PRES" + suffix + "_QC"][profile] == b"1"))
                            expected.append(np.interp(row["pressure"], p[good], v[good]))
                            self.assertAlmostEqual(expected[-1], obs["value"])
                if len(expected) == 2:
                    self.assertAlmostEqual(row["delta"], expected[1] - expected[0])
                else:
                    self.assertIsNone(row["delta"])
        self.assertEqual(result["pairs"][1]["rows"][0]["before"]["status"], "qc_rejected")

    def test_native_precision_exact_and_self_control(self):
        result = run(A, A, levels=(5.9, 10, 100))
        self.assertTrue(result["self_control"])
        for pair in result["pairs"]:
            for row in pair["rows"]:
                if row["delta"] is not None:
                    self.assertEqual(row["delta"], 0)
        self.assertEqual(result["pairs"][0]["rows"][0]["before"]["status"], "exact")

    def test_adjusted_fill_never_substitutes_raw(self):
        def change(v):
            v["DATA_MODE"][0] = b"A"
            v["TEMP_ADJUSTED"][0, 95] = v["TEMP_ADJUSTED"]._FillValue
        result = run(self.mutate(A, change), B, levels=(100,), params=("TEMP",))
        row = result["pairs"][0]["rows"][0]
        self.assertEqual(row["before"]["status"], "missing_parameter")
        self.assertIsNone(row["delta"])

    def test_relaxed_qc(self):
        row = run(levels=(1,), qc="13", indices=(1, 1))["pairs"][0]["rows"][0]
        self.assertEqual(row["before"]["status"], "linear")
        self.assertEqual(row["after"]["status"], "linear")
        self.assertIsNotNone(row["delta"])

    def test_pairing_constraints(self):
        with self.assertRaisesRegex(ValueError, "consecutive"):
            run(B, A)
        with self.assertRaisesRegex(ValueError, "out of range"):
            run(indices=(0, -1))
        def change(v):
            v["DIRECTION"][0] = b"D"
        modified = self.mutate(B, change)
        self.assertEqual(run(A, modified)["unpaired"], [[0], [0]])
        with self.assertRaisesRegex(ValueError, "same float/direction"):
            run(A, modified, indices=(0, 0))

    def test_ambiguous_scheme_and_reordering(self):
        def ambiguity(v):
            v["VERTICAL_SAMPLING_SCHEME"][1] = v["VERTICAL_SAMPLING_SCHEME"][0].copy()
        ambiguous = self.mutate(B, ambiguity)
        with self.assertRaisesRegex(ValueError, "ambiguous"):
            run(A, ambiguous)
        self.assertEqual(len(run(A, ambiguous, indices=(0, 0))["pairs"]), 1)
        def reverse(v):
            for x in v.values():
                if x.dimensions and x.dimensions[0] == "N_PROF":
                    x[:] = x[:][::-1].copy()
        pairs = run(A, self.mutate(B, reverse))["pairs"]
        self.assertEqual([(p["before"], p["after"]) for p in pairs], [(0, 1), (1, 0)])

    def test_cli_save_reopen_and_bad_input(self):
        with tempfile.TemporaryDirectory() as temp:
            dest = Path(temp) / "report.json"
            cmd = [sys.executable, "isobars.py", "compare", str(A), str(B), "--levels", "100"]
            result = subprocess.run(cmd, capture_output=True, check=True)
            dest.write_bytes(result.stdout)
            self.assertEqual(len(json.loads(dest.read_text())["pairs"]), 2)
            tab = subprocess.check_output([sys.executable, "isobars.py", "table", str(dest)], text=True)
            self.assertIn("next_minus_first", tab)
            self.assertIn("0.198855", tab)
            for args in [["--max-gap", "0"], ["--qc", "9"], ["--levels", "nan"]]:
                err = subprocess.run(cmd + args, capture_output=True)
                self.assertEqual(err.returncode, 2)
                self.assertFalse(err.stdout)

if __name__ == "__main__":
    unittest.main()

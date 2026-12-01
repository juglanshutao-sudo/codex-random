import tempfile
import unittest
from pathlib import Path

import numpy as np
from scipy.io import netcdf_file
from verify import cli, read


def fixture(path, attrs):
    with netcdf_file(path, "w") as ds:
        ds.createDimension("n", 4)
        v = ds.createVariable("flags", "b", ("n",))
        for key, value in attrs.items():
            setattr(v, key, value)
        v[:] = np.array([0, 127, -56, -1], dtype="i1")


class Byte(unittest.TestCase):
    def test_domain_and_flags(self):
        cases = [
            ({"_Unsigned": "true", "valid_range": np.array([0, 250], "i2")}, [0, 127, 200, 255], ["valid"] * 3 + ["above"]),
            ({"_Unsigned": "true", "valid_max": np.int8(-6)}, [0, 127, 200, 255], ["valid"] * 3 + ["above"]),
            ({"_Unsigned": "true", "valid_min": np.int32(200)}, [0, 127, 200, 255], ["below"] * 2 + ["valid"] * 2),
            ({"valid_range": np.array([0, 255], "i2")}, [0, 127, 200, 255], ["valid"] * 4),
            ({"valid_min": np.int32(-60)}, [0, 127, -56, -1], ["valid"] * 4),
            ({"_Unsigned": "false", "valid_max": np.int16(100)}, [0, 127, -56, -1], ["valid", "above", "valid", "valid"]),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            for count, (attrs, packed, reasons) in enumerate(cases):
                with self.subTest(attrs=attrs):
                    src, out = Path(tmp) / "byte.nc", Path(tmp) / str(count)
                    fixture(src, attrs)
                    cli("audit", src, "flags", "--out", out, "--per-status", 4)
                    _, rows = read(out)
                    self.assertEqual([int(row["stored"]) for row in rows], [0, 127, -56, -1])
                    self.assertEqual([int(row["packed"]) for row in rows], packed)
                    self.assertEqual([row["status"] for row in rows], reasons)

    def test_outside_domain_and_error_cleanup(self):
        for attrs in ({"_Unsigned": "true", "valid_min": np.int16(-1)},
                      {"_Unsigned": "true", "valid_max": np.int16(256)},
                      {"_Unsigned": "false", "valid_max": np.int32(250)},
                      {"valid_range": np.array([-1, 255], "i2")}):
            with self.subTest(attrs=attrs), tempfile.TemporaryDirectory() as tmp:
                src, out = Path(tmp) / "byte.nc", Path(tmp) / "out"
                fixture(src, attrs)
                proc = cli("audit", src, "flags", "--out", out, check=False)
                self.assertEqual(proc.returncode, 2)
                self.assertIn("outside interpreted byte domain", proc.stderr)
                self.assertNotIn("Warning", proc.stderr)
                self.assertFalse(out.exists())

    def test_invalid_point_has_one_diagnostic(self):
        with tempfile.TemporaryDirectory() as tmp:
            src, out = Path(tmp) / "byte.nc", Path(tmp) / "out"
            fixture(src, {})
            proc = cli("audit", src, "flags", "--out", out, "--point", "8", check=False)
            self.assertEqual(proc.returncode, 2)
            self.assertEqual(proc.stderr.count("\n"), 1)
            self.assertIn("outside zero-based shape", proc.stderr)
            self.assertFalse(out.exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)

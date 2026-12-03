from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
import tempfile
import unittest

import numpy as np
from scipy.io import netcdf_file

import ragged


class AssignedTimeTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.directory = Path(self.tmp.name)
        self.source = self.directory / "clock.nc"

    def source_with(self, values, attrs=None, kind="i"):
        with netcdf_file(self.source, "w") as f:
            f.featureType = "timeSeries"
            f.createDimension("station", 1)
            f.createDimension("report", len(values))
            identifier = f.createVariable("id", "i", ("station",))
            identifier.cf_role = "timeseries_id"
            identifier[:] = [123]
            owner = f.createVariable("receiver", "i", ("report",))
            owner.instance_dimension = "station"
            owner[:] = 0
            time = f.createVariable("when", kind, ("report",))
            clock_attrs = {"units": "seconds since 2001-01-01", "standard_name": "time"}
            clock_attrs.update(attrs or {})
            for name, val in clock_attrs.items():
                if val is not None:
                    setattr(time, name, val)
            time[:] = values
        return self.source

    def reject(self, values, attrs, kind="i"):
        source = self.source_with(values, attrs, kind)
        target = self.directory / "unpublished.nc"
        for args in (["audit", source], ["repack", source, target, "--to", "contiguous"]):
            out, err = StringIO(), StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                self.assertEqual(ragged.main(list(map(str, args))), 2)
            self.assertIn("when", err.getvalue())
            self.assertEqual(out.getvalue(), "")
        self.assertFalse(target.exists())
        self.assertEqual(list(self.directory.glob(".cf-repack-*")), [])

    def test_missing_default_explicit_and_vector(self):
        cases = [
            ("i", [-2147483647,60,120], {}),
            ("h", [-32767,60,120], {}),
            ("i", [-2147483647,60,120], {"standard_name": None}),
            ("f", [0,1,9.969209968386869e36], {}),
            ("d", [0,1,9.969209968386869e36], {}),
            ("i", [-10,60,120], {"_FillValue": np.int32(-10)}),
            ("i", [1,60,120], {"missing_value": np.array([-5,60], dtype="i4")}),
        ]
        for kind, values, attrs in cases:
            with self.subTest(kind=kind, attrs=attrs):
                self.reject(values, attrs, kind)

    def test_range_limits_apply_before_unpacking(self):
        for attrs in [{"valid_range": np.array([0,8], "i4")},
                      {"valid_min": np.int32(1)}, {"valid_max": np.int32(8)},
                      {"valid_range": np.array([0,8], "i4"), "scale_factor": np.float32(.1)}]:
            with self.subTest(attrs=attrs):
                self.reject([0,5,9], attrs)

    def test_malformed_metadata_identifies_clock(self):
        for attrs in [
            {"valid_range": np.array([0,4,9], "i4")}, {"valid_range": np.array([9,0], "i4")},
            {"valid_min": b"0"}, {"valid_max": np.float32(9)},
            {"valid_range": np.array([0,9], "i4"), "valid_min": np.int32(0)},
            {"_FillValue": np.array([-2,-1], "i4")}, {"scale_factor": np.float32(np.nan)},
            {"add_offset": np.array([1,2], "f4")},
        ]:
            with self.subTest(attrs=attrs):
                self.reject([0,5,9], attrs)

    def test_endpoints_packed_negative_scale_and_byte_exception(self):
        cases = [
            ("i", [0,5,9], {"valid_range": np.array([0,9], "i4"), "scale_factor": np.float32(.1)}),
            ("h", [9,3,0], {"valid_min": np.int16(0), "valid_max": np.int16(9),
                            "scale_factor": np.float32(-2), "add_offset": np.float32(100)}),
            ("b", [-128,-127,0], {}),
        ]
        for i, (kind, values, attrs) in enumerate(cases):
            with self.subTest(kind=kind, attrs=attrs):
                self.source_with(values, attrs, kind)
                model = ragged.read(self.source)
                output = self.directory / f"positive-{i}.nc"
                ragged.publish(ragged.repack(model, "contiguous"), output)
                self.assertTrue(output.is_file())

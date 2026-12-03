import ctypes
import ctypes.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import numpy as np
from scipy.io import netcdf_file

import ragged
from examples.make_stream import make

ROOT = Path(__file__).resolve().parents[1]


class StationArchiveTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.work = Path(self.temp.name)
        self.src = self.work / "stream.nc"
        make(self.src)

    def cli(self, *args, ok=True):
        proc = subprocess.run([sys.executable, str(ROOT / "ragged.py"), *map(str, args)],
                              text=True, capture_output=True)
        self.assertEqual(proc.returncode, 0 if ok else 2, proc.stderr)
        return json.loads(proc.stdout) if ok else proc.stderr

    def test_real_files_and_expected_reordering(self):
        archive, restored = self.work / "archive.nc", self.work / "restored.nc"
        self.assertEqual(self.cli("audit", self.src)["counts"], [3, 0, 3])
        self.assertTrue(self.cli("repack", self.src, archive, "--to", "contiguous")["has_inverse"])
        with netcdf_file(archive, mmap=False) as f:
            np.testing.assert_array_equal(f.variables["raw_channels"][:], [[1,2,4,0,3,5],[101,102,104,100,103,105]])
            np.testing.assert_array_equal(f.variables["drybulb"][:], [143,-32768,155,220,210,212])
            np.testing.assert_array_equal(f.variables["qc"][:], [0,1,0,0,0,0])
            self.assertEqual(f.variables["drybulb"].typecode(), "h")
        self.cli("repack", archive, restored, "--to", "indexed")
        self.assertTrue(self.cli("verify", self.src, restored)["equivalent"])
        with netcdf_file(restored, mmap=False) as f:
            self.assertEqual(f.variables["owner"].long_name, b"radio station assignment")
            np.testing.assert_array_equal(f.variables["owner"][:], [2,0,0,2,0,2])

    def test_both_classic_file_versions_and_unlimited_axis(self):
        for version in (1, 2):
            source, packed, recovered = [self.work / f"{n}-{version}.nc" for n in ["src","pack","out"]]
            make(source, version=version, unlimited=True, writer=ragged.ClassicWriter)
            ds = ragged.read(source)
            ragged.publish(ragged.repack(ds, "contiguous"), packed)
            ragged.publish(ragged.repack(ragged.read(packed), "indexed"), recovered)
            ragged.compare(ds, ragged.read(recovered))
            self.assertIsNone(ragged.read(recovered).dims["obs"])

    @unittest.skipUnless(ctypes.util.find_library("netcdf"), "independent netCDF-C reader unavailable")
    def test_independent_netcdf_c_reads_scalar_plus_record_output(self):
        source, packed = self.work / "record.nc", self.work / "c-readable.nc"
        make(source, unlimited=True, writer=ragged.ClassicWriter)
        ragged.publish(ragged.repack(ragged.read(source), "contiguous"), packed)
        lib = ctypes.CDLL(ctypes.util.find_library("netcdf"))
        handle, var = ctypes.c_int(), ctypes.c_int()
        self.assertEqual(lib.nc_open(bytes(packed), 0, ctypes.byref(handle)), 0)
        try:
            self.assertEqual(lib.nc_inq_varid(handle, b"clock", ctypes.byref(var)), 0)
            ticks = (ctypes.c_int * 6)()
            self.assertEqual(lib.nc_get_var_int(handle, var, ticks), 0)
            self.assertEqual(list(ticks), [0,5,9,1,3,7])
        finally:
            lib.nc_close(handle)

    def test_foreign_contiguous_keeps_missing_and_empty_counts(self):
        ds = ragged.repack(ragged.read(self.src), "contiguous")
        del ds.attrs[ragged.META], ds.variables[ragged.ORDER]
        marker = ds.variables["row_size"]
        marker.attrs["_FillValue"] = np.int32(-77)
        marker.data[1] = -77
        out = self.work / "indexed.nc"
        ragged.publish(ragged.repack(ds, "indexed"), out)
        recovered = ragged.repack(ragged.read(out), "contiguous")
        ragged.compare(ds, recovered)

    def test_index_out_of_range_and_no_partial_output(self):
        with netcdf_file(self.src, "a") as f:
            f.variables["owner"][3] = 3
        out = self.work / "never.nc"
        self.assertIn("index outside", self.cli("repack", self.src, out, "--to", "contiguous", ok=False))
        self.assertFalse(out.exists())
        self.assertEqual(list(self.work.glob(".cf-repack-*")), [])

    def test_reserved_slot_and_malformed_counts(self):
        original = ragged.read(self.src)
        original.variables["owner"].data[0] = -32767
        with self.assertRaisesRegex(ragged.Problem, "unassigned"):
            ragged.inspect(original)
        ds = ragged.repack(ragged.read(self.src), "contiguous")
        ds.variables["row_size"].data[:] = [1,-1,6]
        with self.assertRaisesRegex(ragged.Problem, "nonnegative"):
            ragged.inspect(ds)
        ds.variables["row_size"].data[:] = [1,0,4]
        with self.assertRaisesRegex(ragged.Problem, "covering"):
            ragged.inspect(ds)

    def test_reference_station_and_time_checks(self):
        for case, regex in [("ids", "duplicate"), ("bounds", "vertex"), ("ref", "absent"), ("time", "increase")]:
            with self.subTest(case=case):
                ds = ragged.read(self.src)
                if case == "ids":
                    ds.variables["callsign"].data[1] = ds.variables["callsign"].data[0]
                if case == "bounds":
                    ds.variables["clock"].attrs["bounds"] = b"lat"
                if case == "ref":
                    ds.variables["drybulb"].attrs["coordinates"] = b"unknown"
                if case == "time":
                    ds.variables["clock"].data[2] = 0
                with self.assertRaisesRegex(ragged.Problem, regex):
                    ragged.inspect(ds)

    def test_permutation_tampering_is_detected(self):
        packed = self.work / "archive.nc"
        self.cli("repack", self.src, packed, "--to", "contiguous")
        with netcdf_file(packed, "a") as f:
            var = f.variables[ragged.ORDER]
            var[[0, 1]] = var[[1, 0]]
        self.assertIn("provenance", self.cli("audit", packed, ok=False))

    def test_existing_file_and_bad_format(self):
        out = self.work / "existing.nc"
        out.write_bytes(b"sentinel")
        self.assertIn("already exists", self.cli("repack", self.src, out, "--to", "contiguous", ok=False))
        self.assertEqual(out.read_bytes(), b"sentinel")
        self.assertIn("CDF-1", self.cli("audit", out, ok=False))


if __name__ == "__main__":
    unittest.main()

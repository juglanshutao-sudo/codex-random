import gzip
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import numpy as np
from scipy.io import netcdf_file

from examples.make_stream import make

ROOT = Path(__file__).resolve().parents[1]


class GzipStorageTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)
        self.original = self.directory / "source.nc"
        make(self.original)
        self.wrapped = self.directory / "incoming.dat"
        self.wrapped.write_bytes(gzip.compress(self.original.read_bytes(), mtime=0))

    def call(self, *args, code=0):
        p = subprocess.run([sys.executable, str(ROOT / "ragged.py"), *map(str, args)],
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, code, p.stderr)
        return json.loads(p.stdout) if not code else p.stderr

    def test_content_detection_and_independent_read(self):
        self.assertEqual(self.call("audit", self.wrapped)["counts"], [3,0,3])
        stored = self.directory / "stations.nc.gz"
        self.call("repack", self.wrapped, stored, "--to", "contiguous")
        raw = self.directory / "decompressed.nc"
        raw.write_bytes(gzip.decompress(stored.read_bytes()))
        with netcdf_file(raw, mmap=False) as f:
            np.testing.assert_array_equal(f.variables["clock"][:], [0,5,9,1,3,7])
            self.assertEqual(f.variables["drybulb"]._FillValue, -32768)
        restored = self.directory / "restored.nc.gz"
        self.call("repack", stored, restored, "--to", "indexed")
        self.assertTrue(self.call("verify", self.original, restored)["equivalent"])
        self.assertTrue(self.call("verify", self.wrapped, restored)["equivalent"])
        self.assertIn("already exists", self.call("repack", self.wrapped, stored, "--to", "contiguous", code=2))

    def test_corrupt_payload_and_incomplete_trailer_leave_no_output(self):
        payload = self.wrapped.read_bytes()
        for name, broken in [("checksum", payload[:-8] + bytes(b ^ 255 for b in payload[-8:])),
                             ("truncated", payload[:-4]), ("wrong-format", gzip.compress(b"Not CDF"))]:
            with self.subTest(name=name):
                src, out = self.directory / name, self.directory / f"{name}.nc.gz"
                src.write_bytes(broken)
                self.call("repack", src, out, "--to", "contiguous", code=2)
                self.assertFalse(out.exists())
                self.assertFalse(list(self.directory.glob(".cf-repack-*")))

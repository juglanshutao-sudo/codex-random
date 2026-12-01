import csv
from ctypes.util import find_library
from decimal import Decimal
import hashlib
import io
import json
from pathlib import Path
import struct
import subprocess
import sys
import unittest

import hduatlas as atlas
from fixture import calibration, hdu, image
from oracle import SAMPLE, cfitsio_aperture

ROOT = Path(__file__).resolve().parents[1]


def read(window, data):
    file = io.BytesIO(data)
    obj = atlas.walk(file)[0]
    return list(atlas.pixel_rows(file, obj, *window))


def cli(*args, check=True):
    return subprocess.run([sys.executable, str(ROOT / "hduatlas.py"), *map(str, args)],
                          check=check, capture_output=True, text=True)


class ReaderTests(unittest.TestCase):
    def test_archive_integrity_and_inventory(self):
        self.assertEqual(hashlib.sha256(SAMPLE.read_bytes()).hexdigest(),
                         "03e3c41e5722bc95def2a2b905adebbfde8273dd19ba4ebdd0b73fced84e286c")
        result = json.loads(cli("inspect", SAMPLE, "--json").stdout)
        self.assertEqual([(h["header_byte"], h["data_byte"], h["data_bytes"]) for h in result],
                         [(0, 5760, 0), (5760, 20160, 47600), (69120, 74880, 280)])
        self.assertEqual(result[2]["axes"], [10, 7])

    def test_export_reopens(self):
        rows = list(csv.DictReader(io.StringIO(cli("cutout", SAMPLE, "aperture", 4, 3, 7, 5).stdout)))
        self.assertEqual([int(row["physical"]) for row in rows], [1,1,1,1,1,3,3,3,1,3,3,3])
        self.assertEqual([(int(r["x"]), int(r["y"])) for r in rows],
                         [(x, y) for y in range(3,6) for x in range(4,8)])

    @unittest.skipUnless(find_library("cfitsio"), "optional libcfitsio oracle unavailable")
    def test_all_archive_pixels_against_cfitsio(self):
        rows = csv.DictReader(io.StringIO(cli("cutout", SAMPLE, 2, 1, 1, 10, 7).stdout))
        self.assertEqual([int(row["physical"]) for row in rows], cfitsio_aperture())

    def test_scaling_blank_units_and_signedness(self):
        self.assertEqual(calibration(), (ROOT / "samples" / "calibration.fits").read_bytes())
        rows = read((1,1,3,2), calibration())
        self.assertEqual([r[4] for r in rows], [9,10,11,"",Decimal("74.25"),Decimal("9.5")])
        self.assertEqual(rows[3], (0,1,2,-32768,"","blank","adu/s"))

    def test_decimal_scale_preserves_small_offset(self):
        data = image(8,1,1,[("BSCALE","1D+120"),("BZERO","1")],bytes([1]))
        self.assertEqual(read((1,1,1,1),data)[0][4],10**120+1)

    def test_exact_unsigned_64(self):
        data = image(64, 2, 1, [("BZERO", "9223372036854775808")],
                     struct.pack(">2q", -(2**63), 2**63-1))
        self.assertEqual([r[4] for r in read((1,1,2,1), data)], [0,2**64-1])

    def test_float_and_integer_formats(self):
        for bits, fmt, v in ((8,"B",255),(16,"h",-17),(32,"i",99999),(64,"q",2**52+3),
                             (-32,"f",1.25),(-64,"d",-2.125)):
            with self.subTest(bits=bits):
                self.assertEqual(read((1,1,1,1), image(bits,1,1,data=struct.pack(">"+fmt,v)))[0][4],v)
        rows = read((1,1,2,1), image(-32,2,1,data=struct.pack(">2f", float("nan"),float("inf"))))
        self.assertEqual([(r[4],r[5]) for r in rows], [("","nan"),(float("inf"),"infinite")])

    def test_skip_table_heap_across_block(self):
        primary = hdu([("SIMPLE","T"),("BITPIX","8"),("NAXIS","0")])
        table = hdu([("XTENSION","'BINTABLE'"),("BITPIX","8"),("NAXIS","2"),("NAXIS1","80"),
                     ("NAXIS2","36"),("PCOUNT","1"),("GCOUNT","1")], bytes(2881))
        extension = hdu([("XTENSION","'IMAGE'"),("BITPIX","8"),("NAXIS","2"),("NAXIS1","1"),
                         ("NAXIS2","1"),("PCOUNT","0"),("GCOUNT","1"),("EXTNAME","'A/B''C'")], b"M")
        file = io.BytesIO(primary+table+extension)
        objects = atlas.walk(file)
        self.assertEqual(objects[2].start, 11520)
        self.assertEqual(atlas.select(objects, "A/B'C"), objects[2])
        self.assertEqual(list(atlas.pixel_rows(file, objects[2],1,1,1,1))[0][4], 77)

    def test_inventory_skips_payload(self):
        class Counted(io.BytesIO):
            total = 0
            def read(self, n=-1):
                block = super().read(n)
                self.total += len(block)
                return block
        file = Counted(SAMPLE.read_bytes())
        obj = atlas.walk(file)[2]
        self.assertEqual(file.total, (2+5+2)*2880)
        amount = file.total
        list(atlas.pixel_rows(file,obj,4,3,7,5))
        self.assertEqual(file.total-amount, 12*4)

    def test_reject_malformed_and_invalid_windows(self):
        sample = calibration()
        for data in (b"", b"SIMPLE", sample[:-1], sample.replace(b"END ", b"NON ", 1),
                     sample.replace(b"BITPIX  ", b"INVALID ", 1)):
            with self.subTest(length=len(data)), self.assertRaises(atlas.FitsError):
                atlas.walk(io.BytesIO(data))
        for args in (("pixel", SAMPLE, 1, 1, 1), ("pixel", SAMPLE, 2, 0, 1),
                     ("cutout", SAMPLE, 2, 3, 2, 2, 3), ("pixel", SAMPLE, "UNKNOWN",1,1)):
            result = cli(*args, check=False)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(result.stdout, "")
            self.assertNotIn("Traceback", result.stderr)

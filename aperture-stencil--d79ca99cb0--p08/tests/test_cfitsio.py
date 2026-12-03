"""Independent conformance checks; skipped if the optional CFITSIO library is absent."""
import ctypes as c
from ctypes.util import find_library
import io
from pathlib import Path
import tempfile
import unittest

from stencil import parse_regions, raster


@unittest.skipUnless(find_library("cfitsio"), "optional CFITSIO library absent")
class FitsReference(unittest.TestCase):
    def test_read_fits_and_compare_1008_memberships(self):
        lib = c.CDLL(find_library("cfitsio"))
        status = c.c_int()
        ptr = c.c_void_p
        integer = c.POINTER(c.c_int)
        lib.fits_read_ascii_region.argtypes = [c.c_char_p, ptr, c.POINTER(ptr), integer]
        lib.fits_in_region.argtypes = [c.c_double, c.c_double, ptr]
        lib.fits_free_region.argtypes = [ptr]
        lib.ffopen.argtypes = [c.POINTER(ptr), c.c_char_p, c.c_int, integer]
        lib.ffgisz.argtypes = [ptr, c.c_int, c.POINTER(c.c_long), integer]
        lib.ffgpvb.argtypes = [ptr, c.c_long, c.c_longlong, c.c_longlong, c.c_ubyte,
                               c.POINTER(c.c_ubyte), integer, integer]
        lib.ffclos.argtypes = [ptr, integer]
        width, height = 18, 14
        specs = ["circle(9.15,7.35,4.24)", "annulus(7.17,6.12,1.26,4.43)",
                 "ellipse(8.23,7.77,5.13,2.62,33.3)", "box(10.25,6.37,6.12,3.42,-48.3)"]
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            for spec in specs:
                with self.subTest(spec=spec):
                    raw = f"image\n{spec}\n".encode()
                    reg = folder / "ref.reg"
                    reg.write_bytes(raw)
                    stream = io.BytesIO()
                    raster(parse_regions(raw), width, height, stream)
                    fits = folder / "mask.fits"
                    fits.write_bytes(stream.getvalue())
                    rgn, fptr = ptr(), ptr()
                    lib.fits_read_ascii_region(bytes(reg), None, c.byref(rgn), c.byref(status))
                    self.assertEqual(status.value, 0)
                    try:
                        expected = bytes(lib.fits_in_region(x, y, rgn)
                                         for y in range(1, height + 1) for x in range(1, width + 1))
                    finally:
                        lib.fits_free_region(rgn)
                    lib.ffopen(c.byref(fptr), bytes(fits), 0, c.byref(status))
                    self.assertEqual(status.value, 0)
                    try:
                        dims = (c.c_long * 2)()
                        lib.ffgisz(fptr, 2, dims, c.byref(status))
                        data = (c.c_ubyte * (width * height))()
                        nulls = c.c_int()
                        lib.ffgpvb(fptr, 1, 1, len(data), 0, data, c.byref(nulls), c.byref(status))
                        self.assertEqual(status.value, 0)
                        self.assertEqual(tuple(dims), (width, height))
                        self.assertEqual(bytes(data), expected)
                    finally:
                        lib.ffclos(fptr, c.byref(status))
                    self.assertEqual(status.value, 0)

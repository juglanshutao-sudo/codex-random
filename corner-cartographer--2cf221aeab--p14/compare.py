"""Cross-check the scanline and cell algorithms, optionally using native GEOS."""
import argparse
import ctypes as c
from ctypes.util import find_library
import itertools
import json
import random
from contextlib import ExitStack
from corner import polygonize, polygonize_rows, wkt


class Geos:
    def __init__(self, cleanup):
        name = find_library("geos_c")
        if name is None:
            raise RuntimeError("--geos requires the GEOS C API")
        self.lib = c.CDLL(name)
        ptr = c.c_void_p
        def bind(name, result, *args):
            f = getattr(self.lib, name)
            f.restype, f.argtypes = result, args
            return f
        self.version = bind("GEOSversion", c.c_char_p)().decode()
        finish = bind("GEOS_finish_r", None, ptr)
        h = self.handle = bind("GEOS_init_r", ptr)()
        cleanup.callback(finish, h)
        destroy_reader = bind("GEOSWKTReader_destroy_r", None, ptr, ptr)
        self.reader = bind("GEOSWKTReader_create_r", ptr, ptr)(h)
        cleanup.callback(destroy_reader, h, self.reader)
        self.read = bind("GEOSWKTReader_read_r", ptr, ptr, ptr, c.c_char_p)
        self.valid = bind("GEOSisValid_r", c.c_byte, ptr, ptr)
        self.area = bind("GEOSArea_r", c.c_int, ptr, ptr, c.POINTER(c.c_double))
        self.destroy = bind("GEOSGeom_destroy_r", None, ptr, ptr)

    def check(self, result):
        geom = self.read(self.handle, self.reader, wkt(result).encode())
        assert geom, "GEOS could not import WKT"
        try:
            assert self.valid(self.handle, geom) == 1, "invalid multipolygon"
            area = c.c_double()
            assert self.area(self.handle, geom, c.byref(area)) == 1
            assert area.value == result.area
        finally:
            self.destroy(self.handle, geom)


def masks(size, seed):
    order = list(itertools.product(range(size),repeat=2))
    for bits in range(1 << len(order)):
        yield size, size, {p for i,p in enumerate(order) if bits >> i & 1}
    rng = random.Random(seed)
    for i in range(120):
        yield 14, 13, {(x,y) for x in range(14) for y in range(13)
                       if rng.random() < (i % 11 + 1) / 13}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--size", choices=[3,4], type=int, default=3)
    p.add_argument("--geos", action="store_true")
    args = p.parse_args()
    with ExitStack() as cleanup:
        geos = Geos(cleanup) if args.geos else None
        count = 0
        for w,h,cells in masks(args.size, 303180):
            lines = ("".join("#" if (x,y) in cells else "." for x in range(w))
                     for y in reversed(range(h)))
            result = polygonize_rows(lines)
            assert result == polygonize(cells), cells
            if geos:
                geos.check(result)
            count += 1
        print(json.dumps({"count":count, "exhaustive_size":args.size, "seed":303180,
                          "random_masks":120, "geos":geos.version if geos else None}))


if __name__ == "__main__":
    main()

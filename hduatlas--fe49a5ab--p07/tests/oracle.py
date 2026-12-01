"""Optional, independent oracle for the bundled Kepler aperture. Requires libcfitsio."""
import ctypes as c
from ctypes.util import find_library
from pathlib import Path
import struct

SAMPLE = next((Path(__file__).resolve().parents[1] / "samples").glob("kplr*.fits"))


def cfitsio_aperture():
    lib = c.CDLL(find_library("cfitsio") or "libcfitsio.so")
    pointer, status, kind = c.c_void_p(), c.c_int(), c.c_int()
    result = (c.c_double * 70)()

    def check(code):
        if code:
            raise RuntimeError(f"CFITSIO status {code}")

    check(lib.ffopen(c.byref(pointer), bytes(SAMPLE), 0, c.byref(status)))
    try:
        check(lib.ffmahd(pointer, 3, c.byref(kind), c.byref(status)))
        axes = (c.c_long * 2)()
        check(lib.ffgisz(pointer, 2, axes, c.byref(status)))
        assert list(axes) == [10, 7]
        any_null = c.c_int()
        check(lib.ffgpv(pointer, 82, c.c_longlong(1), c.c_longlong(70),
                        None, result, c.byref(any_null), c.byref(status)))
        return list(result)
    finally:
        check(lib.ffclos(pointer, c.byref(c.c_int())))


if __name__ == "__main__":
    # This probe uses offsets read from the archived Q0 headers, before building a general walker.
    table_data = 20160
    table_bytes = 476 * 100
    after_table = table_data + ((table_bytes + 2879) // 2880) * 2880
    image_data = after_table + 2 * 2880
    with SAMPLE.open("rb") as f:
        f.seek(after_table)
        assert f.read(8) == b"XTENSION"
        f.seek(image_data)
        direct = list(struct.unpack(">70i", f.read(280)))
    reference = cfitsio_aperture()
    assert reference == direct
    print(f"table payload {table_bytes} B; next header {after_table}; image data {image_data}")
    for y in range(7):
        print(*direct[y*10:y*10+10])
    print("CFITSIO matched all 70 pixels of HDU 2 APERTURE")

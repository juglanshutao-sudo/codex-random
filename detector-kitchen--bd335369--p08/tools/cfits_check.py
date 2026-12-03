"""Independent FITS decoding through the system CFITSIO shared library."""
import ctypes as C
from ctypes.util import find_library
import os

import numpy as np


def read(path):
    lib = C.CDLL(find_library("cfitsio") or "libcfitsio.so.10")
    fp = C.c_void_p()
    status = C.c_int()
    null = C.c_double(float("nan"))
    any_null = C.c_int()
    axes = (C.c_long * 2)()
    n, bitpix = C.c_int(), C.c_int()
    for name, signature in {
        "ffopen": [C.POINTER(C.c_void_p), C.c_char_p, C.c_int, C.POINTER(C.c_int)],
        "ffgipr": [C.c_void_p, C.c_int, C.POINTER(C.c_int), C.POINTER(C.c_int),
                   C.POINTER(C.c_long), C.POINTER(C.c_int)],
        "ffgpv": [C.c_void_p, C.c_int, C.c_longlong, C.c_longlong, C.c_void_p,
                  C.c_void_p, C.POINTER(C.c_int), C.POINTER(C.c_int)],
        "ffclos": [C.c_void_p, C.POINTER(C.c_int)],
    }.items():
        getattr(lib, name).argtypes = signature
    lib.ffopen(C.byref(fp), os.fsencode(path), 0, C.byref(status))
    if status.value:
        raise OSError(f"CFITSIO open {path}: status {status.value}")
    try:
        lib.ffgipr(fp, 2, C.byref(bitpix), C.byref(n), axes, C.byref(status))
        if status.value or n.value != 2:
            raise ValueError(f"CFITSIO geometry {path}: status {status.value}, axes {n.value}")
        image = np.empty((axes[1], axes[0]), dtype=np.float64)
        lib.ffgpv(fp, 82, 1, image.size, C.byref(null), image.ctypes.data,
                  C.byref(any_null), C.byref(status))
        if status.value:
            raise OSError(f"CFITSIO pixel read {path}: status {status.value}")
        return image, bitpix.value
    finally:
        close_status = C.c_int()
        lib.ffclos(fp, C.byref(close_status))

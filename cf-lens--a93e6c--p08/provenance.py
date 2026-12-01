"""Report identity and an independent read of exported storage codes via netCDF-C."""
import ctypes as ct
import ctypes.util
import hashlib
import json
import math
import os


FILES = ("summary.json", "samples.csv")


def report_id(contents):
    digest = hashlib.sha256(b"CF Lens report receipt v1\x00")
    for name in FILES:
        digest.update(name.encode("ascii") + b"\x00")
        digest.update(hashlib.sha256(contents[name]).digest())
    return digest.hexdigest()


def check_native_codes(path, name, rows):
    libname = ctypes.util.find_library("netcdf")
    if not libname:
        raise ValueError("verify needs the netCDF-C shared library (libnetcdf)")
    lib = ct.CDLL(libname)
    intp = ct.POINTER(ct.c_int)
    sizep = ct.POINTER(ct.c_size_t)
    prototypes = {"nc_open": [ct.c_char_p, ct.c_int, intp],
                  "nc_inq_varid": [ct.c_int, ct.c_char_p, intp],
                  "nc_inq_varndims": [ct.c_int, ct.c_int, intp],
                  "nc_get_var1_double": [ct.c_int, ct.c_int, sizep, ct.POINTER(ct.c_double)],
                  "nc_close": [ct.c_int]}
    for function, types in prototypes.items():
        getattr(lib, function).argtypes = types
        getattr(lib, function).restype = ct.c_int
    lib.nc_strerror.argtypes = [ct.c_int]
    lib.nc_strerror.restype = ct.c_char_p
    lib.nc_inq_libvers.argtypes = []
    lib.nc_inq_libvers.restype = ct.c_char_p

    def checked(status):
        if status:
            raise ValueError("netCDF-C: " + lib.nc_strerror(status).decode())

    dataset, variable = ct.c_int(), ct.c_int()
    checked(lib.nc_open(os.fsencode(path), 0, ct.byref(dataset)))
    try:
        checked(lib.nc_inq_varid(dataset, name.encode("utf-8"), ct.byref(variable)))
        rank = ct.c_int()
        checked(lib.nc_inq_varndims(dataset, variable, ct.byref(rank)))
        for row in rows:
            index = json.loads(row["index"])
            if not isinstance(index, list) or len(index) != rank.value or any(type(i) is not int or i < 0 for i in index):
                raise ValueError(f"netCDF-C sample index does not match variable dimensions: {index}")
            where = (ct.c_size_t * len(index))(*index) if index else None
            actual = ct.c_double()
            checked(lib.nc_get_var1_double(dataset, variable, where, ct.byref(actual)))
            exported = float(row["stored"])
            if exported != actual.value and not (math.isnan(exported) and math.isnan(actual.value)):
                raise ValueError(f"netCDF-C stored code differs at {index}")
    finally:
        checked(lib.nc_close(dataset))
    return lib.nc_inq_libvers().decode().split()[0]

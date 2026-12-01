"""Independent decoder check of all archived primary arrays, using the system CFITSIO library."""
import ctypes as c
import ctypes.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
lib = c.CDLL(ctypes.util.find_library("cfitsio") or "libcfitsio.so")
# Public C API: open disk file, get image parameters, read signed 16-bit image, close.
I, L, V, LL = c.c_int, c.c_long, c.c_void_p, c.c_longlong
P = c.POINTER
lib.ffdkopn.argtypes = [P(V),c.c_char_p,I,P(I)]
lib.ffgipr.argtypes = [V,I,P(I),P(I),P(L),P(I)]
lib.ffgpv.argtypes = [V,I,LL,LL,V,V,P(I),P(I)]
lib.ffclos.argtypes = [V,P(I)]
lib.ffvers.argtypes = [P(c.c_float)]


def check(path):
    fp, status, bitpix, naxis, dims = V(), I(), I(), I(), (L*2)()
    lib.ffdkopn(c.byref(fp),bytes(path),0,c.byref(status))
    assert status.value == 0, (path,status.value)
    try:
        lib.ffgipr(fp,2,c.byref(bitpix),c.byref(naxis),dims,c.byref(status))
        assert (bitpix.value,naxis.value,*dims) == (16,2,48,32) and status.value == 0
        values = (c.c_short * (dims[0]*dims[1]))()
        anynul = I()
        lib.ffgpv(fp,21,1,len(values),None,values,c.byref(anynul),c.byref(status))
        assert status.value == 0 and not anynul.value
        return {"file":str(path.relative_to(ROOT)), "size":list(dims), "BITPIX":bitpix.value,
                "min":min(values),"max":max(values),"sum":sum(values)}
    finally:
        close_status = I()
        lib.ffclos(fp,c.byref(close_status))
        assert close_status.value == 0


if __name__ == "__main__":
    ver = c.c_float()
    lib.ffvers(c.byref(ver))
    print(json.dumps({"cfitsio":round(ver.value,3),"images":[check(p) for p in sorted((ROOT / "sample").rglob("*"))
                                                         if p.suffix in {".fit",".fits",".fts"}]},indent=2))

"""Independent data source: deterministic synthetic FITS with CFITSIO's checksums."""
import argparse
import ctypes as c
import ctypes.util
import os
from pathlib import Path
import struct
import tempfile


def card(key, value):
    field = value.ljust(20) if value.startswith("'") else value.rjust(20)
    return f"{key:<8}= {field}".ljust(80).encode("ascii")


def hdu(cards, data, pad=b"\0", history=0):
    header = b"".join(card(*item) for item in cards)
    header += b"HISTORY  Deterministic synthetic observation".ljust(80) * history
    header += card("DATASUM", "'0'") + card("CHECKSUM", "'0000000000000000'")
    header += b"END".ljust(80)
    return header + b" " * (-len(header) % 2880) + data + pad * (-len(data) % 2880)


def unsigned_fixture():
    image = hdu([("SIMPLE", "T"), ("BITPIX", "16"), ("NAXIS", "1"),
                 ("NAXIS1", "3"), ("EXTEND", "T"), ("OBJECT", "'LAMP    '")],
                struct.pack(">3h", -2, 256, 17))
    table = hdu([("XTENSION", "'BINTABLE'"), ("BITPIX", "8"), ("NAXIS", "2"),
                 ("NAXIS1", "8"), ("NAXIS2", "1"), ("PCOUNT", "8"), ("GCOUNT", "1"),
                 ("TFIELDS", "1"), ("TTYPE1", "'COUNTS  '"), ("TFORM1", "'1PJ(2)  '"),
                 ("EXTNAME", "'EVENTS  '")], struct.pack(">4i", 2, 0, 11, 53), history=35)
    labels = hdu([("XTENSION", "'TABLE   '"), ("BITPIX", "8"), ("NAXIS", "2"),
                  ("NAXIS1", "5"), ("NAXIS2", "2"), ("PCOUNT", "0"), ("GCOUNT", "1"),
                  ("TFIELDS", "1"), ("TTYPE1", "'LABEL   '"), ("TBCOL1", "1"),
                  ("TFORM1", "'A5      '"), ("EXTNAME", "'LABELS  '")], b"NorthSouth", b" ")
    return image + table + labels


class Reference:
    def __init__(self):
        name = ctypes.util.find_library("cfitsio")
        if not name:
            raise RuntimeError("Reference generation requires libcfitsio.")
        self.lib = c.CDLL(name)

    def examine(self, path, index):
        handle, status = c.c_void_p(), c.c_int()
        self.lib.ffopen(c.byref(handle), os.fsencode(path), 0, c.byref(status))
        try:
            self.lib.ffmahd(handle, index, None, c.byref(status))
            datasum, hdusum = c.c_ulong(), c.c_ulong()
            self.lib.ffgcks(handle, c.byref(datasum), c.byref(hdusum), c.byref(status))
            data_ok, hdu_ok = c.c_int(), c.c_int()
            self.lib.ffvcks(handle, c.byref(data_ok), c.byref(hdu_ok), c.byref(status))
            if status.value:
                raise RuntimeError(f"CFITSIO status {status.value}, HDU {index}")
            return datasum.value, hdusum.value, data_ok.value, hdu_ok.value
        finally:
            if handle.value:
                self.lib.ffclos(handle, c.byref(c.c_int()))

    def sign(self, target):
        # ffesum encodes CFITSIO's independently computed HDU sum.
        raw = unsigned_fixture()
        with tempfile.TemporaryDirectory() as temp:
            work = Path(temp) / "unsigned.fits"
            for i in (1, 2, 3):
                work.write_bytes(raw)
                datasum = self.examine(work, i)[0]
                raw = raw.replace(card("DATASUM", "'0'"), card("DATASUM", f"'{datasum}'"), 1)
                work.write_bytes(raw)
                hdusum = self.examine(work, i)[1]
                encoded = c.create_string_buffer(17)
                self.lib.ffesum(c.c_ulong(hdusum), 1, encoded)
                raw = raw.replace(b"'0000000000000000'", b"'" + encoded.value + b"'", 1)
            work.write_bytes(raw)
            for i in (1, 2, 3):
                result = self.examine(work, i)
                assert result[2:] == (1, 1), result
        target.write_bytes(raw)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("path", type=Path)
    parser.add_argument("--generate", action="store_true")
    args = parser.parse_args()
    ref = Reference()
    if args.generate:
        ref.sign(args.path)
    for index in (1, 2, 3):
        print(index, *ref.examine(args.path, index))

"""Optional Linux cross-checks using native zlib and AOSP libsparse."""
import argparse
import ctypes as C
import ctypes.util
import hashlib
import subprocess
import tempfile
import zlib
from pathlib import Path

from generate import logical_image

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--libsparse", default="libsparse.so.0")
args = parser.parse_args()
folder = Path(__file__).resolve().parent
native = C.CDLL(args.libsparse)
native.sparse_file_import.argtypes = [C.c_int, C.c_bool, C.c_bool]
native.sparse_file_import.restype = C.c_void_p
native.sparse_file_destroy.argtypes = [C.c_void_p]
native.sparse_file_destroy.restype = None
src = folder / "checked.simg"
with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    damaged = tmp / "damaged.simg"
    data = bytearray(src.read_bytes())
    data[40] ^= 1
    damaged.write_bytes(data)
    for path, expected in [(src, True), (damaged, False)]:
        with path.open("rb") as f:
            image = native.sparse_file_import(f.fileno(), False, True)
            print(f"libsparse CRC import {path.name}: accepted={bool(image)}")
            if image:
                native.sparse_file_destroy(image)
            if bool(image) != expected:
                raise SystemExit("unexpected native verification result")
    out = tmp / "expanded.raw"
    subprocess.run(["simg2img", str(folder / "release.simg"), str(out)], check=True)
    expanded = out.read_bytes()
    if expanded != logical_image():
        raise SystemExit("unexpected expansion")
    print(f"simg2img expansion: {len(expanded)} bytes, SHA256={hashlib.sha256(expanded).hexdigest()}")

combine = C.CDLL(ctypes.util.find_library("z")).crc32_combine64
combine.argtypes = [C.c_ulong, C.c_ulong, C.c_int64]
combine.restype = C.c_ulong
for word in [b"word", bytes(4)]:
    count = (1 << 40) + 3
    length = 4
    crc = zlib.crc32(b"prefix")
    run = zlib.crc32(word)
    while count:
        if count & 1:
            crc = combine(crc, run, length)
        count >>= 1
        if count:
            run = combine(run, run, length)
        length *= 2
    print(f"zlib crc32_combine64: prefix + {word.hex()} x 1099511627779: {crc:08x}")

"""Generate the demonstration file using AOSP libsparse (host-side only)."""
import argparse
import ctypes as C
import os
import sys
from pathlib import Path

BLOCK = 4096
PATTERN = bytes.fromhex("78563412")


def raw_block(seed):
    return bytes((index * 29 + seed) % 251 for index in range(BLOCK))


def logical_image():
    return raw_block(7) + PATTERN * (2 * BLOCK // 4) + bytes(3 * BLOCK) + raw_block(11)


def generate(output, library):
    api = C.CDLL(library)
    ptr, u32, u64 = C.c_void_p, C.c_uint32, C.c_uint64
    signatures = {
        "sparse_file_new": (ptr, [u32, C.c_int64]),
        "sparse_file_destroy": (None, [ptr]),
        "sparse_file_add_data": (C.c_int, [ptr, ptr, u64, u32]),
        "sparse_file_add_fill": (C.c_int, [ptr, u32, u64, u32]),
        "sparse_file_write": (C.c_int, [ptr, C.c_int, C.c_bool, C.c_bool, C.c_bool]),
    }
    for name, (result, args) in signatures.items():
        fn = getattr(api, name)
        fn.argtypes, fn.restype = args, result
    image = api.sparse_file_new(BLOCK, 7 * BLOCK)
    if not image:
        raise MemoryError("sparse_file_new")
    buffers = [C.create_string_buffer(raw_block(seed)) for seed in (7, 11)]
    try:
        for start, buf in zip((0, 6), buffers):
            if api.sparse_file_add_data(image, buf, BLOCK, start):
                raise RuntimeError("sparse_file_add_data")
        if api.sparse_file_add_fill(image, int.from_bytes(PATTERN, "little"), 2 * BLOCK, 1):
            raise RuntimeError("sparse_file_add_fill")
        with output.open("wb") as stream:
            if api.sparse_file_write(image, stream.fileno(), False, True, False):
                raise RuntimeError("sparse_file_write")
    finally:
        api.sparse_file_destroy(image)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--library", default="libsparse.so.0")
    parser.add_argument("--expected-raw", type=Path)
    args = parser.parse_args()
    if sys.byteorder != "little":
        parser.error("fixture generation requires a little-endian host")
    generate(args.output, args.library)
    if args.expected_raw:
        args.expected_raw.write_bytes(logical_image())

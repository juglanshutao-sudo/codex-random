"""Produce and independently enumerate the original archive using system libarchive."""
import argparse
import ctypes as ct
from ctypes.util import find_library
from pathlib import Path

P, S, I = ct.c_void_p, ct.c_char_p, ct.c_int
ENTRIES = ("MAPS", "MAPS/NORTH", "MAPS/NORTH/FIELD.TXT", "NOTES", "NOTES/LOG.TXT")


def bind():
    library = ct.CDLL(find_library("archive") or "libarchive.so")
    functions = {}

    def function(name, result, *args):
        f = getattr(library, "archive_" + name)
        f.restype, f.argtypes = result, args
        functions[name] = f

    for name in ("write_new", "read_new", "entry_new"):
        function(name, P)
    function("error_string", S, P)
    function("version_string", S)
    for name in ("write_set_format_iso9660", "write_close", "write_free",
                 "read_support_format_iso9660", "read_close", "read_free"):
        function(name, I, P)
    function("write_set_options", I, P, S)
    function("write_open_filename", I, P, S)
    function("read_open_filename", I, P, S, ct.c_size_t)
    function("entry_set_pathname", None, P, S)
    function("entry_set_mode", None, P, ct.c_uint)
    function("entry_set_size", None, P, ct.c_int64)
    function("entry_set_mtime", None, P, ct.c_long, ct.c_long)
    function("entry_free", None, P)
    function("write_header", I, P, P)
    function("write_data", ct.c_ssize_t, P, S, ct.c_size_t)
    function("read_next_header", I, P, ct.POINTER(P))
    function("entry_pathname", S, P)
    return functions


def checked(api, op, handle, *args):
    result = api[op](handle, *args)
    if result < 0:
        raise RuntimeError(f"{op}: {api['error_string'](handle)!r}")
    return result


def wide_entries():
    folders = tuple(f"F{index:03}" for index in range(190))
    return folders + ("F010/KITE", "F010/KITE/EAST.TXT", "F140/KITE", "F140/KITE/WEST.TXT")


def create(api, file, entries=ENTRIES):
    archive = api["write_new"]()
    try:
        checked(api, "write_set_format_iso9660", archive)
        checked(api, "write_set_options", archive, b"!rockridge,!joliet")
        checked(api, "write_open_filename", archive, bytes(file))
        for name in entries:
            entry = api["entry_new"]()
            try:
                is_file = name.endswith("TXT")
                data = (name + "\n").encode() if is_file else b""
                api["entry_set_pathname"](entry, name.encode())
                api["entry_set_mode"](entry, 0o100644 if is_file else 0o40755)
                api["entry_set_size"](entry, len(data))
                api["entry_set_mtime"](entry, 1600000000, 0)
                checked(api, "write_header", archive, entry)
                if data:
                    assert checked(api, "write_data", archive, data, len(data)) == len(data)
            finally:
                api["entry_free"](entry)
        checked(api, "write_close", archive)
    finally:
        api["write_free"](archive)


def listing(api, file):
    archive = api["read_new"]()
    try:
        checked(api, "read_support_format_iso9660", archive)
        checked(api, "read_open_filename", archive, bytes(file), 16384)
        entry = P()
        names = []
        while checked(api, "read_next_header", archive, ct.byref(entry)) == 0:
            names.append(api["entry_pathname"](entry).decode())
        return sorted(names)
    finally:
        api["read_free"](archive)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("create", "list"))
    parser.add_argument("image", type=Path)
    parser.add_argument("--wide", action="store_true", help="create the multi-sector fixture")
    args = parser.parse_args()
    api = bind()
    if args.action == "create":
        if args.image.exists():
            parser.error("choose a new output path")
        create(api, args.image, wide_entries() if args.wide else ENTRIES)
    print(api["version_string"]().decode(), *listing(api, args.image), sep="\n")

"""Decode whole images via the installed ZBar C API, outside stripecheck."""
import ctypes as c
from ctypes.util import find_library
import json
from pathlib import Path
import sys
from PIL import Image


def decode(path):
    library = find_library("zbar")
    if not library:
        raise SystemExit("the optional independent decoder needs system libzbar")
    z = c.CDLL(library)
    ptr, integer = c.c_void_p, c.c_int
    def api(name, restype, *args):
        fn = getattr(z, "zbar_"+name)
        fn.restype, fn.argtypes = restype, args
        return fn
    create_scanner = api("image_scanner_create", ptr)
    destroy_scanner = api("image_scanner_destroy", None, ptr)
    create_image = api("image_create", ptr)
    destroy_image = api("image_destroy", None, ptr)
    set_size = api("image_set_size", None, ptr, c.c_uint, c.c_uint)
    set_format = api("image_set_format", None, ptr, c.c_ulong)
    set_data = api("image_set_data", None, ptr, ptr, c.c_ulong, ptr)
    scan_image = api("scan_image", integer, ptr, ptr)
    first = api("image_first_symbol", ptr, ptr)
    next_symbol = api("symbol_next", ptr, ptr)
    get_data = api("symbol_get_data", c.c_char_p, ptr)
    scanner, image = create_scanner(), create_image()
    try:
        with Image.open(path) as source:
            im = source.convert("L")
        pixels = c.create_string_buffer(im.tobytes())
        set_size(image, *im.size)
        set_format(image, int.from_bytes(b"Y800", "little"))
        set_data(image, pixels, im.width*im.height, None)
        if scan_image(scanner, image) < 0:
            raise RuntimeError("ZBar failed to process image")
        symbol, codes = first(image), set()
        while symbol:
            codes.add(get_data(symbol).decode("ascii"))
            symbol = next_symbol(symbol)
        return sorted(codes)
    finally:
        destroy_image(image)
        destroy_scanner(scanner)


if __name__ == "__main__":
    print(json.dumps({Path(p).name:decode(p) for p in sys.argv[1:]}, indent=2))

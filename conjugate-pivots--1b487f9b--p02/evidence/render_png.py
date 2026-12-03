"""Optional Linux SVG preview renderer using the system librsvg and GdkPixbuf."""
from ctypes import CDLL, c_char_p, c_void_p
import os
from pathlib import Path
import sys

rsvg = CDLL("librsvg-2.so.2")
pixbuf = CDLL("libgdk_pixbuf-2.0.so.0")
rsvg.rsvg_handle_new_from_file.argtypes = [c_char_p,c_void_p]
rsvg.rsvg_handle_new_from_file.restype = c_void_p
rsvg.rsvg_handle_get_pixbuf.argtypes = [c_void_p]
rsvg.rsvg_handle_get_pixbuf.restype = c_void_p
pixbuf.gdk_pixbuf_savev.argtypes = [c_void_p,c_char_p,c_char_p,c_void_p,c_void_p,c_void_p]
for arg in sys.argv[1:]:
    path = Path(arg)
    handle = rsvg.rsvg_handle_new_from_file(os.fsencode(path),None)
    if not handle:
        sys.exit(f"Cannot load {path}")
    image = rsvg.rsvg_handle_get_pixbuf(handle)
    if not image or not pixbuf.gdk_pixbuf_savev(image,os.fsencode(path.with_suffix(".png")),b"png",None,None,None):
        sys.exit(f"Cannot render {path}")

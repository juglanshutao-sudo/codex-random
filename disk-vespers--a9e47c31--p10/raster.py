"""Raster proof for Linux installations with librsvg and Cairo."""
import argparse
import ctypes as C
from ctypes.util import find_library
from pathlib import Path


def raster(svg, png, scale):
    rsvg = C.CDLL(find_library('rsvg-2'))
    cairo = C.CDLL(find_library('cairo'))
    gobj = C.CDLL(find_library('gobject-2.0'))
    ptr, integer, real, string = C.c_void_p, C.c_int, C.c_double, C.c_char_p
    def bind(lib, fn, result, *arguments):
        function = getattr(lib, fn)
        function.argtypes = arguments
        function.restype = result
        return function
    load = bind(rsvg, 'rsvg_handle_new_from_file', ptr, string, ptr)
    canvas = bind(cairo, 'cairo_image_surface_create', ptr, integer, integer, integer)
    context = bind(cairo, 'cairo_create', ptr, ptr)
    zoom = bind(cairo, 'cairo_scale', None, ptr, real, real)
    draw = bind(rsvg, 'rsvg_handle_render_cairo', integer, ptr, ptr)
    write = bind(cairo, 'cairo_surface_write_to_png', integer, ptr, string)
    destroy = bind(cairo, 'cairo_destroy', None, ptr)
    release = bind(cairo, 'cairo_surface_destroy', None, ptr)
    unref = bind(gobj, 'g_object_unref', None, ptr)
    handle = load(bytes(svg), None)
    if not handle:
        raise ValueError(f'could not load {svg}')
    surface = canvas(0,round(760*scale),round(930*scale))
    cr = context(surface)
    try:
        zoom(cr, scale, scale)
        if not draw(handle,cr) or write(surface,bytes(png)):
            raise OSError('failed to draw or write proof')
    finally:
        destroy(cr)
        release(surface)
        unref(handle)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('svg',type=Path)
    ap.add_argument('png',type=Path)
    ap.add_argument('--scale',type=float,default=1)
    args = ap.parse_args()
    if not .1 <= args.scale <= 5:
        ap.error('scale must be between 0.1 and 5')
    raster(args.svg,args.png,args.scale)

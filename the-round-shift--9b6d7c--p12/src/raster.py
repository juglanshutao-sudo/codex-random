"""Minimal bindings to the stable librsvg/Cairo C API for an in-memory SVG plate."""
import ctypes as c
from ctypes.util import find_library
from PIL import Image

def bind(lib, name, args, result):
    fn=getattr(lib,name);fn.argtypes=args;fn.restype=result
    return fn

class Rectangle(c.Structure):
    _fields_=[(n,c.c_double) for n in ('x','y','width','height')]

rsvg=c.CDLL(find_library('rsvg-2')); cairo=c.CDLL(find_library('cairo')); obj=c.CDLL(find_library('gobject-2.0'))
P=c.c_void_p; I=c.c_int
new_svg=bind(rsvg,'rsvg_handle_new_from_data',[c.c_char_p,c.c_size_t,P],P)
paint=bind(rsvg,'rsvg_handle_render_document',[P,P,c.POINTER(Rectangle),P],I)
new_surface=bind(cairo,'cairo_image_surface_create_for_data',[P,I,I,I,I],P)
new_context=bind(cairo,'cairo_create',[P],P)
flush=bind(cairo,'cairo_surface_flush',[P],None)
del_context=bind(cairo,'cairo_destroy',[P],None)
del_surface=bind(cairo,'cairo_surface_destroy',[P],None)
unref=bind(obj,'g_object_unref',[P],None)

class Pixels:
    def __init__(self,xml,w,h):
        self.buffer=c.create_string_buffer(w*h*4)
        self.size=(w,h)
        data=xml.encode()
        handle=new_svg(data,len(data),None)
        if not handle:raise ValueError('SVG parse failed')
        surface=new_surface(self.buffer,1,w,h,4*w)
        cr=new_context(surface)
        try:
            if not paint(handle,cr,c.byref(Rectangle(0,0,w,h)),None):raise ValueError('SVG paint failed')
            flush(surface)
        finally:
            del_context(cr); del_surface(surface); unref(handle)
    def get_data(self):return self.buffer
    def write_to_png(self,target):
        Image.frombuffer('RGB',self.size,self.buffer,'raw','BGRX',0,1).save(target)

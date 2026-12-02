"""Cross-check the shipped font using FreeType's public color APIs."""
import ctypes as c
import ctypes.util
from pathlib import Path
from fontTools.ttLib import TTFont

class Iterator(c.Structure):
    _fields_ = [('num_layers',c.c_uint),('layer',c.c_uint),('p',c.c_void_p)]

class Color(c.Structure):
    _fields_ = [('blue',c.c_ubyte),('green',c.c_ubyte),('red',c.c_ubyte),('alpha',c.c_ubyte)]

def verify():
    so = ctypes.util.find_library('freetype')
    if so is None:
        raise SystemExit('FreeType shared library is required for this independent check')
    ft = c.CDLL(so)
    pointer = c.c_void_p
    def bind(name, ret, *args):
        fn=getattr(ft,name)
        fn.argtypes=args
        fn.restype=ret
        return fn
    init=bind('FT_Init_FreeType',c.c_int,c.POINTER(pointer))
    new=bind('FT_New_Face',c.c_int,pointer,c.c_char_p,c.c_long,c.POINTER(pointer))
    select=bind('FT_Palette_Select',c.c_int,pointer,c.c_ushort,c.POINTER(c.POINTER(Color)))
    next_layer=bind('FT_Get_Color_Glyph_Layer',c.c_ubyte,pointer,c.c_uint,c.POINTER(c.c_uint),c.POINTER(c.c_uint),c.POINTER(Iterator))
    done_face=bind('FT_Done_Face',c.c_int,pointer)
    done_lib=bind('FT_Done_FreeType',c.c_int,pointer)
    lib,face=pointer(),pointer()
    path=Path(__file__).resolve().parents[1]/'samples/soundings.ttf'
    assert init(c.byref(lib))==0
    try:
        assert new(lib,bytes(path),0,c.byref(face))==0
        try:
            with TTFont(path) as font:
                for name,rows in font['COLR'].ColorLayers.items():
                    gid=font.getGlyphID(name)
                    iterator=Iterator()
                    layer,color=c.c_uint(),c.c_uint()
                    actual=[]
                    while next_layer(face,gid,c.byref(layer),c.byref(color),c.byref(iterator)):
                        actual.append((layer.value,color.value))
                    assert actual==[(font.getGlyphID(r.name),r.colorID) for r in rows]
                    print(name,actual)
                for n,rows in enumerate(font['CPAL'].palettes):
                    ptr=c.POINTER(Color)()
                    assert select(face,n,c.byref(ptr))==0
                    actual=[(p.red,p.green,p.blue,p.alpha) for p in (ptr[i] for i in range(len(rows)))]
                    assert actual==[(r.red,r.green,r.blue,r.alpha) for r in rows]
                    print('palette',n,actual)
        finally:
            done_face(face)
    finally:
        done_lib(lib)
if __name__=='__main__':
    verify()

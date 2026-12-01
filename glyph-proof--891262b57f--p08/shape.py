"""Minimal bindings for the stable HarfBuzz C ABI, with code-point clusters."""
import ctypes as c
from ctypes.util import find_library

P = c.c_void_p
U = c.c_uint32
I = c.c_int
B = c.c_char_p


class Info(c.Structure):
    _fields_ = [(k, U) for k in ('gid', 'mask', 'cluster', 'var1', 'var2')]


class Position(c.Structure):
    _fields_ = [(k, c.c_int32) for k in ('xa', 'ya', 'xo', 'yo', 'var')]


class Feature(c.Structure):
    _fields_ = [(k, U) for k in ('tag', 'value', 'start', 'end')]


def bind(lib, name, result, *args):
    fn = getattr(lib, 'hb_' + name)
    fn.argtypes = list(args)
    fn.restype = result
    return fn


class Shaper:
    def __init__(self):
        name = find_library('harfbuzz')
        if not name:
            raise ValueError('HarfBuzz shared library unavailable')
        lib = c.CDLL(name)
        self.version = bind(lib, 'version_string', B)().decode()
        self.blob = bind(lib, 'blob_create', P, B, U, I, P, P)
        self.face = bind(lib, 'face_create', P, P, U)
        self.font = bind(lib, 'font_create', P, P)
        self.font_funcs = bind(lib, 'ot_font_set_funcs', None, P)
        self.buffer = bind(lib, 'buffer_create', P)
        self.add = bind(lib, 'buffer_add_codepoints', None, P, c.POINTER(U), I, U, I)
        self.dir = bind(lib, 'direction_from_string', I, B, I)
        self.script = bind(lib, 'script_from_string', U, B, I)
        self.lang = bind(lib, 'language_from_string', P, B, I)
        self.set_dir = bind(lib, 'buffer_set_direction', None, P, I)
        self.set_script = bind(lib, 'buffer_set_script', None, P, U)
        self.set_lang = bind(lib, 'buffer_set_language', None, P, P)
        self.do_shape = bind(lib, 'shape', None, P, P, c.POINTER(Feature), U)
        self.get_info = bind(lib, 'buffer_get_glyph_infos', c.POINTER(Info), P, c.POINTER(U))
        self.get_pos = bind(lib, 'buffer_get_glyph_positions', c.POINTER(Position), P, c.POINTER(U))
        self.destroy = {key: bind(lib, key+'_destroy', None, P)
                        for key in ('blob','face','font','buffer')}

    def open_font(self, data):
        blob = self.blob(data, len(data), 0, None, None)  # HB_MEMORY_MODE_DUPLICATE
        face = self.face(blob, 0)
        font = self.font(face)
        self.font_funcs(font)
        self.destroy['face'](face)
        self.destroy['blob'](blob)
        return font

    def run(self, font, row):
        buf = self.buffer()
        try:
            chars = (U * len(row['text']))(*map(ord, row['text']))
            self.add(buf, chars, len(chars), 0, len(chars))
            self.set_dir(buf, self.dir(row['direction'].encode(), -1))
            self.set_script(buf, self.script(row['script'].encode(), -1))
            self.set_lang(buf, self.lang(row['language'].encode(), -1))
            features = [Feature(int.from_bytes(k.encode(),'big'), v, 0, 0xffffffff)
                        for k, v in row['features'].items()]
            self.do_shape(font, buf, (Feature * len(features))(*features), len(features))
            n = U()
            info = self.get_info(buf, c.byref(n))
            pos = self.get_pos(buf, c.byref(n))
            return [(info[i].gid, info[i].cluster,
                     (pos[i].xa, pos[i].ya, pos[i].xo, pos[i].yo)) for i in range(n.value)]
        finally:
            self.destroy['buffer'](buf)

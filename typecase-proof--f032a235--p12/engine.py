"""Read one static sfnt face with HarfBuzz. Cluster indices are UTF-8 byte offsets."""
import ctypes as C
from ctypes.util import find_library
from contextlib import contextmanager


class Info(C.Structure):
    _fields_ = [(k, C.c_uint32) for k in ("codepoint", "mask", "cluster", "var1", "var2")]


class Position(C.Structure):
    _fields_ = [(k, C.c_int32) for k in ("x_advance", "y_advance", "x_offset", "y_offset", "var")]


class Feature(C.Structure):
    _fields_ = [("tag", C.c_uint32), ("value", C.c_uint32),
                ("start", C.c_uint), ("end", C.c_uint)]


class Engine:
    def __init__(self):
        library = find_library("harfbuzz")
        if not library:
            raise ValueError("install the HarfBuzz shared library (libharfbuzz0b on Debian)")
        self.lib = C.CDLL(library)
        p, u, i, s = C.c_void_p, C.c_uint, C.c_int, C.c_char_p
        signatures = {
            "version_string": (s, []), "blob_create": (p, [s, u, i, p, p]),
            "face_create": (p, [p, u]), "face_get_upem": (u, [p]),
            "font_create": (p, [p]), "ot_font_set_funcs": (None, [p]),
            "font_set_scale": (None, [p, i, i]), "buffer_create": (p, []),
            "buffer_add_utf8": (None, [p, s, i, u, i]),
            "language_from_string": (p, [s, i]), "buffer_set_language": (None, [p, p]),
            "script_from_string": (u, [s, i]), "buffer_set_script": (None, [p, u]),
            "direction_from_string": (i, [s, i]), "buffer_set_direction": (None, [p, i]),
            "shape": (None, [p, p, C.POINTER(Feature), u]),
            "buffer_get_glyph_infos": (C.POINTER(Info), [p, C.POINTER(u)]),
            "buffer_get_glyph_positions": (C.POINTER(Position), [p, C.POINTER(u)]),
        }
        for kind in ("blob", "face", "font", "buffer"):
            signatures[kind + "_destroy"] = (None, [p])
        for name, (returns, args) in signatures.items():
            func = getattr(self.lib, "hb_" + name)
            func.restype, func.argtypes = returns, args
            setattr(self, name, func)
        self.version = self.version_string().decode("ascii")

    @contextmanager
    def open(self, data):
        blob = self.blob_create(data, len(data), 0, None, None)  # HB_MEMORY_MODE_DUPLICATE
        face = self.face_create(blob, 0)
        font = self.font_create(face)
        try:
            self.ot_font_set_funcs(font)
            upem = self.face_get_upem(face)
            self.font_set_scale(font, upem, upem)
            yield font, upem
        finally:
            self.font_destroy(font)
            self.face_destroy(face)
            self.blob_destroy(blob)

    def run(self, font, text, language, features):
        buf = self.buffer_create()
        try:
            raw = text.encode("utf-8")
            self.buffer_add_utf8(buf, raw, len(raw), 0, len(raw))
            self.buffer_set_language(buf, self.language_from_string(language.encode("ascii"), -1))
            self.buffer_set_script(buf, self.script_from_string(b"Latn", -1))
            self.buffer_set_direction(buf, self.direction_from_string(b"ltr", -1))
            flags = (Feature * len(features))(*[
                Feature(int.from_bytes(k.encode("ascii"), "big"), v, 0, 0xffffffff)
                for k, v in sorted(features.items())])
            self.shape(font, buf, flags, len(flags))
            length = C.c_uint()
            infos = self.buffer_get_glyph_infos(buf, C.byref(length))
            positions = self.buffer_get_glyph_positions(buf, None)
            glyphs = []
            x = y = 0
            for index in range(length.value):
                info, pos = infos[index], positions[index]
                if info.codepoint == 0:
                    raise ValueError(f"missing glyph in {text!r} at UTF-8 byte {info.cluster}")
                glyphs.append(dict(gid=info.codepoint, cluster=info.cluster, pen=[x, y],
                                   offset=[pos.x_offset, pos.y_offset],
                                   advance=[pos.x_advance, pos.y_advance],
                                   origin=[x + pos.x_offset, y + pos.y_offset]))
                x += pos.x_advance
                y += pos.y_advance
            return dict(advance=[x, y], glyphs=glyphs)
        finally:
            self.buffer_destroy(buf)

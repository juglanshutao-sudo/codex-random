"""Optional HarfBuzz C API bridge for one face and one variation instance."""
from contextlib import ExitStack
import ctypes as c
from ctypes.util import find_library


class Variation(c.Structure):
    _fields_ = [('tag', c.c_uint32), ('value', c.c_float)]


def compare(rows, blob, face_index, glyph_count, upem, direction, axes):
    library = find_library('harfbuzz')
    if library is None:
        raise ValueError('HarfBuzz shared library unavailable; install libharfbuzz or omit --harfbuzz')
    hb = c.CDLL(library)
    pointer, uint, integer = c.c_void_p, c.c_uint, c.c_int

    def bind(name, result, *params):
        fn = getattr(hb, name)
        fn.restype, fn.argtypes = result, params
        return fn

    bind('hb_blob_create', pointer, c.c_char_p, uint, integer, pointer, pointer)
    bind('hb_blob_destroy', None, pointer)
    bind('hb_face_create', pointer, pointer, uint)
    bind('hb_face_destroy', None, pointer)
    bind('hb_face_get_upem', uint, pointer)
    bind('hb_face_get_glyph_count', uint, pointer)
    bind('hb_font_create', pointer, pointer)
    bind('hb_font_destroy', None, pointer)
    bind('hb_ot_font_set_funcs', None, pointer)
    bind('hb_font_set_scale', None, pointer, integer, integer)
    bind('hb_font_set_variations', None, pointer, c.POINTER(Variation), uint)
    bind('hb_direction_from_string', integer, c.c_char_p, integer)
    bind('hb_ot_layout_get_ligature_carets', uint, pointer, integer, uint, uint,
         c.POINTER(uint), c.POINTER(c.c_int32))
    bind('hb_version_string', c.c_char_p)

    with ExitStack() as stack:
        raw = hb.hb_blob_create(blob, len(blob), 0, None, None)  # HB_MEMORY_MODE_DUPLICATE
        stack.callback(hb.hb_blob_destroy, raw)
        face = hb.hb_face_create(raw, face_index)
        stack.callback(hb.hb_face_destroy, face)
        if hb.hb_face_get_upem(face) != upem or hb.hb_face_get_glyph_count(face) != glyph_count:
            raise ValueError('HarfBuzz and fontTools read different face metrics; use an uncompressed SFNT')
        font = hb.hb_font_create(face)
        stack.callback(hb.hb_font_destroy, font)
        hb.hb_ot_font_set_funcs(font)
        hb.hb_font_set_scale(font, upem, upem)
        coords = (Variation * len(axes))(*(Variation(int.from_bytes(tag.encode('ascii'), 'big'), val)
                                           for tag, val in axes.items()))
        hb.hb_font_set_variations(font, coords, len(coords))
        flow = hb.hb_direction_from_string(direction.encode(), -1)
        for row in rows:
            args = (font, flow, row['gid'], 0)
            count = uint(0)
            size = hb.hb_ot_layout_get_ligature_carets(*args, c.byref(count), None)
            values = (c.c_int32 * size)()
            count.value = size
            hb.hb_ot_layout_get_ligature_carets(*args, c.byref(count), values)
            positions = list(values[:count.value])
            declaration = row['carets']
            if len(positions) != len(declaration):
                comparison = 'count-differs'
            elif not declaration:
                comparison = 'both-empty'
            elif direction in ('ltr', 'rtl') and all(v['format'] == 1 for v in declaration):
                design = [v['design_coordinate'] for v in declaration]
                comparison = 'matches-design' if positions == design else 'coordinates-differ'
            else:
                comparison = 'count-matches'
            if comparison in {'count-differs', 'coordinates-differ'}:
                row['findings'].append('runtime-disagreement')
            row['harfbuzz'] = {'positions': positions, 'comparison': comparison}

    return {'version': hb.hb_version_string().decode(), 'direction': direction, 'axes': axes,
            'scale': [upem, upem], 'ppem': [0, 0]}

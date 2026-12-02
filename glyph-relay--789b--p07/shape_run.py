"""Shape one candidate run of a saved Glyph Relay report with native HarfBuzz."""
import argparse
from contextlib import ExitStack
import ctypes as C
from ctypes.util import find_library
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

from glyph_relay import read_report

class GlyphInfo(C.Structure):
    _fields_ = [(k,C.c_uint32) for k in ('codepoint','mask','cluster','var1','var2')]

class GlyphPosition(C.Structure):
    _fields_ = [(k,C.c_int32) for k in ('x_advance','y_advance','x_offset','y_offset','var')]

def open_harfbuzz():
    name = find_library('harfbuzz')
    if not name:
        raise ValueError('HarfBuzz shared library required for shape_run (Debian: libharfbuzz0b)')
    hb = C.CDLL(name)
    ptr, uint, string, integer = C.c_void_p, C.c_uint, C.c_char_p, C.c_int
    signatures = {
        'version_string': (string,[]), 'blob_create': (ptr,[string,uint,integer,ptr,ptr]),
        'face_create': (ptr,[ptr,uint]), 'face_get_upem': (uint,[ptr]),
        'font_create': (ptr,[ptr]), 'ot_font_set_funcs': (None,[ptr]),
        'font_set_scale': (None,[ptr,integer,integer]), 'buffer_create': (ptr,[]),
        'buffer_add_utf8': (None,[ptr,string,integer,uint,integer]),
        'direction_from_string': (integer,[string,integer]), 'direction_to_string': (string,[integer]),
        'script_from_string': (uint,[string,integer]), 'language_from_string': (ptr,[string,integer]),
        'buffer_set_language': (None,[ptr,ptr]), 'buffer_set_script': (None,[ptr,uint]),
        'buffer_set_direction': (None,[ptr,integer]), 'buffer_guess_segment_properties': (None,[ptr]),
        'buffer_get_direction': (integer,[ptr]), 'buffer_get_script': (uint,[ptr]),
        'shape': (None,[ptr,ptr,ptr,uint]),
        'buffer_get_glyph_infos': (C.POINTER(GlyphInfo),[ptr,C.POINTER(uint)]),
        'buffer_get_glyph_positions': (C.POINTER(GlyphPosition),[ptr,C.POINTER(uint)])
    }
    for obj in ('blob','face','font','buffer'):
        signatures[obj+'_destroy'] = (None,[ptr])
    for key,(returns,parameters) in signatures.items():
        function = getattr(hb,'hb_'+key)
        function.restype, function.argtypes = returns,parameters
    return hb

def shape(report, ordinal, font_path, bounds, direction, script, language):
    if not 0 <= ordinal < len(report['runs']):
        raise ValueError('run number outside report')
    run = report['runs'][ordinal]
    if run['status'] != 'cmap-candidate':
        raise ValueError('selected run has no candidate font')
    assigned = next(face for face in report['fonts'] if face['id'] == run['font'])
    font_data = font_path.read_bytes()
    if sha256(font_data).hexdigest() != assigned['sha256']:
        raise ValueError('font bytes differ from the assigned face in the audit report')
    first,last = bounds or run['clusters']
    if not run['clusters'][0] <= first < last <= run['clusters'][1]:
        raise ValueError('--clusters must select a nonempty half-open range inside the run')
    if script and not re.fullmatch('[A-Za-z]{4}',script):
        raise ValueError('--script must be a four-letter ISO 15924 tag')
    if not re.fullmatch('[A-Za-z0-9-]+',language):
        raise ValueError('--language must be an ASCII language tag')
    rows = report['clusters']
    raw = ''.join(row['text'] for row in rows).encode()
    start,end = rows[first]['utf8'][0], rows[last-1]['utf8'][1]
    hb = open_harfbuzz()
    with ExitStack() as owned:
        blob = hb.hb_blob_create(font_data,len(font_data),0,None,None)  # HB_MEMORY_MODE_DUPLICATE
        owned.callback(hb.hb_blob_destroy,blob)
        face = hb.hb_face_create(blob,0)
        owned.callback(hb.hb_face_destroy,face)
        upem = hb.hb_face_get_upem(face)
        font = hb.hb_font_create(face)
        owned.callback(hb.hb_font_destroy,font)
        hb.hb_ot_font_set_funcs(font)
        hb.hb_font_set_scale(font,upem,upem)
        buf = hb.hb_buffer_create()
        owned.callback(hb.hb_buffer_destroy,buf)
        hb.hb_buffer_add_utf8(buf,raw,len(raw),start,end-start)
        hb.hb_buffer_set_language(buf,hb.hb_language_from_string(language.encode(),-1))
        if direction:
            hb.hb_buffer_set_direction(buf,hb.hb_direction_from_string(direction.encode(),-1))
        if script:
            hb.hb_buffer_set_script(buf,hb.hb_script_from_string(script.encode(),-1))
        hb.hb_buffer_guess_segment_properties(buf)
        hb.hb_shape(font,buf,None,0)
        count = C.c_uint()
        infos = hb.hb_buffer_get_glyph_infos(buf,C.byref(count))
        positions = hb.hb_buffer_get_glyph_positions(buf,None)
        glyphs = []
        for i in range(count.value):
            info,pos = infos[i],positions[i]
            glyphs.append(dict(gid=info.codepoint,utf8_cluster=info.cluster,
                               advance=[pos.x_advance,pos.y_advance],offset=[pos.x_offset,pos.y_offset]))
        actual_script = hb.hb_buffer_get_script(buf)
        return dict(schema='glyph-relay/shape-1', harfbuzz=hb.hb_version_string().decode(),
                    text_sha256=report['text_sha256'], font_sha256=assigned['sha256'],
                    font=assigned['id'], run=ordinal, clusters=[first,last], utf8=[start,end],
                    text=raw[start:end].decode(), direction=hb.hb_direction_to_string(hb.hb_buffer_get_direction(buf)).decode(),
                    script=actual_script.to_bytes(4,'big').decode() if actual_script else None, language=language,
                    units_per_em=upem, glyph_count=len(glyphs), glyphs=glyphs)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('report',type=Path)
    parser.add_argument('--run',type=int,required=True,help='zero-based run number')
    parser.add_argument('--font',required=True,type=Path,help='original font assigned to this run')
    parser.add_argument('--clusters',type=int,nargs=2,metavar=('FIRST','END'))
    parser.add_argument('--direction',choices=['ltr','rtl','ttb','btt'])
    parser.add_argument('--script',help='ISO 15924 tag, e.g. Arab')
    parser.add_argument('--language',default='und',help='BCP 47 language tag, default und')
    args = parser.parse_args()
    try:
        result = shape(read_report(args.report),args.run,args.font,args.clusters,args.direction,args.script,args.language)
        print(json.dumps(result,ensure_ascii=False,indent=2))
    except (OSError,ValueError,TypeError,KeyError,IndexError) as error:
        print('glyph-relay shape:',error,file=sys.stderr)
        return 2
    return 0

if __name__=='__main__':
    raise SystemExit(main())

"""Static Latin mark-to-base observations and an independent HarfBuzz reader."""
import ctypes as C
import ctypes.util
import hashlib
import os
import re
import unicodedata
from pathlib import Path

import numpy as np
from fontTools import subset
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.ttLib import TTFont


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def latin_codepoints(font):
    """Choose the smallest Latin codepoint for each glyph in the effective Unicode cmap."""
    result = {}
    for cp, glyph in sorted((font.getBestCmap() or {}).items()):
        if unicodedata.name(chr(cp), '').startswith('LATIN '):
            result.setdefault(glyph, cp)
    return result


def coords(value):
    if (not isinstance(value, (list, tuple)) or len(value) != 2 or
            any(type(v) is not int or not -32768 <= v <= 32767 for v in value)):
        raise ValueError('coordinate must be two signed 16-bit integers')
    return list(value)


def xy(anchor):
    if anchor.Format != 1:
        raise ValueError('only static coordinate anchors (format 1) are supported')
    return [anchor.XCoordinate, anchor.YCoordinate]


def mark_table(font):
    if 'fvar' in font or 'glyf' not in font or 'GPOS' not in font:
        raise ValueError('static TrueType outlines and GPOS are required')
    table = font['GPOS'].table
    scripts = {r.ScriptTag: r.Script for r in table.ScriptList.ScriptRecord}
    script = scripts.get('latn') or scripts.get('DFLT')
    if not script or not script.DefaultLangSys:
        raise ValueError('no Latin/default language system')
    lang = script.DefaultLangSys
    features = list(lang.FeatureIndex)
    if lang.ReqFeatureIndex != 65535:
        features.append(lang.ReqFeatureIndex)
    indices = set()
    for i in features:
        feat = table.FeatureList.FeatureRecord[i]
        if feat.FeatureTag == 'mark':
            indices.update(feat.Feature.LookupListIndex)
    mark = font.getBestCmap().get(0x301)
    found = []
    for i in sorted(indices):
        lookup = table.LookupList.Lookup[i]
        if lookup.LookupType not in (4,9):
            continue
        for j, sub in enumerate(lookup.SubTable):
            if lookup.LookupType == 9:
                if sub.ExtensionLookupType != 4:
                    continue
                sub=sub.ExtSubTable
            if mark not in sub.MarkCoverage.glyphs:
                continue
            rec = sub.MarkArray.MarkRecord[sub.MarkCoverage.glyphs.index(mark)]
            bases = {}
            for name, entry in zip(sub.BaseCoverage.glyphs, sub.BaseArray.BaseRecord):
                anchor = entry.BaseAnchor[rec.Class]
                if anchor:
                    bases[name] = xy(anchor)
            found.append(dict(lookup=i, subtable=j, mark=mark, mark_anchor=xy(rec.MarkAnchor),
                              bases=bases, **{'class': rec.Class}))
    if len(found) != 1:
        raise ValueError(f'expected one unambiguous Latin acute mark subtable, found {len(found)}')
    return found[0]


def describe(font, glyph):
    glyf = font['glyf']
    if glyph not in glyf:
        raise ValueError('unknown glyph: ' + glyph)
    g = glyf[glyph]
    if g.isComposite() or g.numberOfContours <= 0:
        raise ValueError('expected simple nonempty outline: ' + glyph)
    points = np.asarray(g.coordinates)
    x, y = points.T
    top = int(y.max())
    low = int(y.min())
    features = [x.min(), x.max(), low, top, font['hmtx'][glyph][0]]
    for fraction in (.25, .5, .75, .9):
        band = x[y >= low + fraction * (top-low)]
        features.extend((band.min(), band.mean(), band.max()))
    geometry = [(int(x.min())+int(x.max()))/2, top]
    fingerprint = hashlib.sha256(points.astype('<i4').tobytes() +
                                 np.asarray(g.endPtsOfContours, dtype='<i4').tobytes() +
                                 bytes(g.flags)).hexdigest()
    return np.asarray(features, dtype=float), geometry, fingerprint


class Position(C.Structure):
    _fields_ = [(k, C.c_int32) for k in ['xadv','yadv','xoff','yoff','spare']]


class GlyphInfo(C.Structure):
    _fields_ = [(k, C.c_uint32) for k in ['glyph','mask','cluster','spare1','spare2']]


def shape(path, text):
    """Use HarfBuzz at design-unit scale; no manual attachment computation."""
    name = ctypes.util.find_library('harfbuzz')
    if not name:
        raise ValueError('system libharfbuzz is required to verify the proof')
    hb = C.CDLL(name)
    ptr, u = C.c_void_p, C.c_uint
    def bind(key, args, result):
        func = getattr(hb, 'hb_' + key)
        func.argtypes, func.restype = args, result
        return func
    blob = bind('blob_create_from_file_or_fail',[C.c_char_p],ptr)(os.fsencode(path))
    if not blob:
        raise ValueError('cannot open shaping font')
    face = bind('face_create',[ptr,u],ptr)(blob,0)
    font = bind('font_create',[ptr],ptr)(face)
    buf = bind('buffer_create',[],ptr)()
    try:
        bind('ot_font_set_funcs',[ptr],None)(font)
        raw = text.encode('utf-8')
        bind('buffer_add_utf8',[ptr,C.c_char_p,C.c_int,u,C.c_int],None)(buf,raw,len(raw),0,len(raw))
        bind('buffer_guess_segment_properties',[ptr],None)(buf)
        bind('shape',[ptr,ptr,ptr,u],None)(font,buf,None,0)
        count = u()
        pos = bind('buffer_get_glyph_positions',[ptr,C.POINTER(u)],C.POINTER(Position))(buf,C.byref(count))
        info = bind('buffer_get_glyph_infos',[ptr,C.POINTER(u)],C.POINTER(GlyphInfo))(buf,C.byref(count))
        return [dict(gid=info[i].glyph,advance=pos[i].xadv,dx=pos[i].xoff,dy=pos[i].yoff) for i in range(count.value)]
    finally:
        for label, obj in [('buffer',buf),('font',font),('face',face),('blob',blob)]:
            bind(label+'_destroy',[ptr],None)(obj)


def rename_proof(font, family):
    names = font['name']
    names.names = [r for r in names.names if r.nameID not in (1,2,3,4,6,16,17,18,21,22)]
    for code, text in [(1,family),(2,'Regular'),(3,family+'-1'),(4,family),(6,family.replace(' ',''))]:
        names.setName(text,code,3,1,0x409)


def build_proof(source, info, chosen, folder):
    """Export a tiny renamed proof; no GPOS modifications to the designer's source."""
    font = TTFont(source, recalcTimestamp=False)
    glyphs = [*chosen, info['mark']]
    if any(not re.fullmatch(r'[a-zA-Z_][a-zA-Z0-9_.]*',g) for g in glyphs):
        raise ValueError('unsupported feature-file glyph name')
    a,b = info['mark_anchor']
    lines = ['languagesystem DFLT dflt;', 'languagesystem latn dflt;',
             f"markClass \\{info['mark']} <anchor {a} {b}> @ACUTE;", 'feature mark {']
    for g, (x,y) in chosen.items():
        lines.append(f'  pos base \\{g} <anchor {x} {y}> mark @ACUTE;')
    lines.append('} mark;')
    fea = '\n'.join(lines)+'\n'
    (folder/'accepted.fea').write_text(fea)
    options = subset.Options()
    options.layout_features = []
    options.glyph_names = True
    options.name_IDs = ['*']
    options.name_languages = ['*']
    sub = subset.Subsetter(options=options)
    sub.populate(glyphs=glyphs)
    sub.subset(font)
    for k in ['GPOS','GDEF','GSUB']:
        if k in font:
            del font[k]
    addOpenTypeFeaturesFromString(font,fea)
    rename_proof(font,'Markseat Proof')
    out = folder/'proof.ttf'
    font.save(out)
    proof = TTFont(out)
    reopened = mark_table(proof)
    if chosen != reopened['bases']:
        raise ValueError('compiled anchors differ from accepted decisions')
    reverse = latin_codepoints(proof)
    checks = {}
    for g, (x,y) in chosen.items():
        rows = shape(out,chr(reverse[g])+'\u0301')
        if len(rows) != 2 or [r['gid'] for r in rows] != [proof.getGlyphID(g),proof.getGlyphID(info['mark'])]:
            raise ValueError('unexpected proof shaping for '+g)
        placed = [rows[0]['advance']+rows[1]['dx']+a,rows[1]['dy']+b]
        if placed != [x,y] or rows[1]['advance'] != 0:
            raise ValueError('HarfBuzz disagrees with accepted position for '+g)
        checks[g] = dict(codepoint=f'U+{reverse[g]:04X}',reopened=[x,y],placed=placed,shaped=rows)
    return checks

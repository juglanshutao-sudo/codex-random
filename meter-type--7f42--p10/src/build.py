"""Construct compatible square-ended stencil outlines and a variable TrueType font."""
from pathlib import Path
import math
import os

from fontTools import varLib
from fontTools.agl import UV2AGL
from fontTools.designspaceLib import AxisDescriptor, DesignSpaceDocument, InstanceDescriptor, SourceDescriptor
from fontTools.fontBuilder import FontBuilder
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib.tables._g_l_y_f import flagOverlapSimple
from fontTools.otlLib.builder import buildStatTable

from alphabet import DRAWINGS
from spacing import KERN

ROOT = Path(__file__).resolve().parents[1]
MASTERS = [(0, 'Scribe'), (45, 'Gauge'), (100, 'Vent')]
SCALE = 6
STAMP = 3879100800  # fixed OpenType timestamp for reproducible binaries


def xy(point):
    return tuple(map(float, point.lstrip('*').split(',')))


def unit(a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    length = math.hypot(dx, dy)
    return dx / length, dy / length


def centerlines(spec, aperture):
    width = 16
    if spec.startswith('w'):
        width, spec = spec.split(':')
        width = float(width[1:])
    tokens = spec.split()
    points = [xy(token) for token in tokens]
    pieces = [[points[0]]]
    for a, b, token in zip(points, points[1:], tokens[1:]):
        if token.startswith('*'):
            tx, ty = unit(a, b)
            half = (4 + .18 * aperture) / 2
            if 2 * half >= math.dist(a, b):
                raise ValueError(f'Cut consumes its segment: {spec}')
            mx, my = (a[0]+b[0])/2, (a[1]+b[1])/2
            pieces[-1].append((mx - tx * half, my - ty * half))
            pieces.append([(mx + tx * half, my + ty * half)])
        pieces[-1].append(b)
    if points[0] == points[-1]:
        if len(pieces) == 1:
            raise ValueError(f'A closed stencil requires a bridge: {spec}')
        pieces[0] = pieces.pop()[:-1] + pieces[0]
    return width, pieces


def stroke(points, radius):
    directions = [unit(a,b) for a,b in zip(points, points[1:])]
    normals = [(-ty, tx) for tx,ty in directions]
    left, right = [], []
    for i,(x,y) in enumerate(points):
        if i in (0, len(points)-1):
            nx,ny = normals[0 if i == 0 else -1]
            tx,ty = directions[0 if i == 0 else -1]
            # Shear both cut faces in the same direction. The cut breathes
            # horizontally on a rail and vertically on a post.
            nx,ny = nx + .15 * tx, ny + .15 * ty
        else:
            a,b = normals[i-1], normals[i]
            projection = 1 + a[0]*b[0] + a[1]*b[1]
            if projection < .03:
                raise ValueError(f'Folded join at {(x,y)}')
            nx,ny = (a[0]+b[0])/projection,(a[1]+b[1])/projection
        left.append((x + nx*radius, y + ny*radius))
        right.append((x - nx*radius, y - ny*radius))
    return [(round(x*SCALE),round(y*SCALE)) for x,y in left+right[::-1]]


def glyph(paths, aperture):
    pen = TTGlyphPen(None)
    for spec in paths:
        width, pieces = centerlines(spec, aperture)
        for piece in pieces:
            outline = stroke(piece, width / 2)
            pen.moveTo(outline[0])
            for point in outline[1:]:
                pen.lineTo(point)
            pen.closePath()
    result = pen.glyph()
    if result.numberOfContours:
        result.flags[0] |= flagOverlapSimple
    return result


def glyph_name(char):
    return UV2AGL.get(ord(char), f'uni{ord(char):04X}')


def build_master(aperture, label, drawings):
    fb = FontBuilder(1000, isTTF=True)
    names = ['.notdef', 'space'] + [glyph_name(c) for c in drawings]
    fb.setupGlyphOrder(names)
    cmap = {ord(c):glyph_name(c) for c in drawings}
    cmap.update({ord(c.lower()):glyph_name(c) for c in drawings if 'A' <= c <= 'Z'})
    cmap.update({32:'space',160:'space'})
    fb.setupCharacterMap(cmap)
    paths = {'.notdef':(90,['14,8 14,122 *68,122 68,8 *14,8','w7:21,20 61,109']),
             'space':(54,[])}
    paths.update({glyph_name(c):data for c,data in drawings.items()})
    outlines = {name:glyph(strokes, aperture) for name,(_,strokes) in paths.items()}
    fb.setupGlyf(outlines)
    fb.setupHorizontalMetrics({name:(round(adv*SCALE), getattr(outlines[name],'xMin',0))
                               for name,(adv,_) in paths.items()})
    fb.setupHorizontalHeader(ascent=880, descent=-210)
    fb.setupNameTable({'familyName':'Meter Type','styleName':label,
                       'fullName':'Meter Type '+label, 'psName':'MeterType-'+label,
                       'uniqueFontIdentifier':'MeterType-1.000-'+label, 'version':'Version 1.000',
                       'designer':'Meter Type Studio', 'copyright':'Copyright 2026 Meter Type contributors.',
                       'licenseDescription':'SIL Open Font License, Version 1.1',
                       'licenseInfoURL':'https://openfontlicense.org/'})
    fb.setupOS2(sTypoAscender=880, sTypoDescender=-210, sTypoLineGap=0, sCapHeight=780,
                sxHeight=780, usWinAscent=900, usWinDescent=220, fsSelection=0xC0, version=4,
                fsType=0)
    pairs = [f'pos {left} {right} {adjustment};' for left, rights in KERN.items()
             for right, adjustment in rights.items() if left in drawings and right in drawings]
    if pairs:
        features = 'languagesystem DFLT dflt; languagesystem latn dflt; feature kern { ' + ' '.join(pairs) + ' } kern;'
        addOpenTypeFeaturesFromString(fb.font, features)
    fb.setupPost()
    fb.setupMaxp()
    fb.font['head'].created = fb.font['head'].modified = STAMP
    fb.font.recalcTimestamp = False
    return fb.font


def build(drawings=DRAWINGS, base=ROOT):
    os.environ.setdefault('SOURCE_DATE_EPOCH','1796083200')
    ds = DesignSpaceDocument()
    axis = AxisDescriptor()
    axis.tag, axis.name = 'APER','Aperture'
    axis.minimum, axis.default, axis.maximum = 0,45,100
    ds.addAxis(axis)
    for value,label in MASTERS:
        filename = f'MeterType-{label}.ttf'
        master = build_master(value,label,drawings)
        master.save(base/'masters'/filename)
        s = SourceDescriptor()
        s.filename,s.name,s.familyName,s.styleName = filename,label,'Meter Type',label
        s.location = {'Aperture':value}
        ds.addSource(s)
        inst = InstanceDescriptor()
        inst.familyName,inst.styleName,inst.location = 'Meter Type',label,s.location
        ds.addInstance(inst)
    designspace = base/'masters'/'MeterType.designspace'
    ds.write(designspace)
    vf, _, _ = varLib.build(designspace)
    buildStatTable(vf, [dict(tag='APER', name='Aperture', values=[
        dict(value=v, name=n, flags=2 if v==45 else 0) for v,n in MASTERS])],
        elidedFallbackName='Gauge')
    vf.recalcTimestamp = False
    target = base/'fonts'/'MeterType-Variable.ttf'
    vf.save(target)
    return target


if __name__ == '__main__':
    print(build())

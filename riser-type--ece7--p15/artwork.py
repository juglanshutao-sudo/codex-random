"""Read flat outlined SVG into portable, filled vector paths."""
from dataclasses import dataclass
from math import isfinite
from pathlib import Path
import re
import xml.etree.ElementTree as ET
from fontTools.pens.basePen import BasePen
from fontTools.svgLib.path import parse_path


@dataclass
class Ink:
    color: str
    rule: str
    path: list

    def mapped(self, func):
        return Ink(self.color, self.rule,
                   [(op, tuple(func(*p) for p in pts)) for op, pts in self.path])


class CubicPen(BasePen):
    def __init__(self):
        super().__init__(None)
        self.ops = []

    def _moveTo(self, point):
        self.ops.append(('M', (point,)))

    def _lineTo(self, point):
        self.ops.append(('L', (point,)))

    def _curveToOne(self, a, b, c):
        self.ops.append(('C', (a, b, c)))

    def _closePath(self):
        self.ops.append(('Z', ()))

    def _endPath(self):
        self._closePath()


def svg_d(ink):
    return ' '.join(op + ' '.join(f'{x:.6f},{y:.6f}' for x, y in pts)
                    for op, pts in ink.path)


def numbers(raw):
    values = [float(v) for v in raw.replace(',', ' ').split()]
    if not all(isfinite(v) and abs(v) <= 1e8 for v in values):
        raise ValueError('SVG has non-finite or excessively large coordinates')
    return values


def parse_ink(d, color, rule):
    pen = CubicPen()
    parse_path(d, pen)
    if not all(isfinite(v) and abs(v) <= 1e9 for _, pts in pen.ops for pt in pts for v in pt):
        raise ValueError('invalid SVG path coordinate')
    return Ink(color, rule, pen.ops)


def read_art(path):
    raw = Path(path).read_bytes()
    if len(raw) > 4_000_000 or b'<!DOCTYPE' in raw.upper():
        raise ValueError("artwork exceeds 4 MB or uses unsupported DOCTYPE")
    root = ET.fromstring(raw)
    if root.tag.split('}')[-1] != 'svg':
        raise ValueError('expected an SVG document')
    view = numbers(root.attrib['viewBox'])
    if len(view) != 4 or min(view[2:]) <= 0:
        raise ValueError('expected a positive SVG viewBox')
    attr = {'svg': {'viewBox', 'width', 'height', 'version'}, 'g': set(),
            'polygon': {'points'}, 'rect': {'x', 'y', 'width', 'height'},
            'path': {'d'}, 'circle': {'cx', 'cy', 'r'}, 'ellipse': {'cx','cy','rx','ry'}}
    inks = []

    def visit(el, color, rule):
        tag = el.tag.split('}')[-1]
        if tag in ('desc', 'title', 'metadata'):
            return
        if tag == 'svg' and el is not root:
            raise ValueError('nested <svg> viewport is unsupported; apply its scale, position and clip to filled paths')
        if tag not in attr:
            raise ValueError(f'unsupported SVG element <{tag}>; flatten to filled paths')
        unknown = set(el.attrib) - attr[tag] - {'fill', 'fill-rule', 'id'}
        if unknown:
            raise ValueError(f'unsupported attribute on <{tag}>: {sorted(unknown)[0]}; flatten first')
        color = el.get('fill', color)
        rule = el.get('fill-rule', rule)
        if rule not in ('evenodd', 'nonzero'):
            raise ValueError('fill-rule must be evenodd or nonzero')
        if not re.fullmatch(r'none|#[0-9a-fA-F]{3}(?:[0-9a-fA-F]{3})?', color):
            raise ValueError('use solid #RGB, #RRGGBB or none')
        if tag in ('svg', 'g'):
            for child in el:
                visit(child, color, rule)
            return
        if color == 'none':
            return
        if len(color) == 4:
            color = '#' + ''.join(c * 2 for c in color[1:])
        if tag == 'path':
            d = el.attrib['d']
        elif tag == 'polygon':
            p = numbers(el.attrib['points'])
            if len(p) < 6 or len(p) % 2:
                raise ValueError('polygon needs at least three x,y pairs')
            d = 'M' + ' '.join(map(str, p)) + 'Z'
        elif tag == 'rect':
            x, y, w, h = [float(el.get(key, '0')) for key in ('x', 'y', 'width', 'height')]
            if min(w, h) <= 0:
                raise ValueError('rect needs positive width and height')
            d = f'M{x} {y}h{w}v{h}h{-w}Z'
        else:
            x, y = float(el.get('cx', '0')), float(el.get('cy', '0'))
            rx, ry = (float(el.attrib['r']),) * 2 if tag == 'circle' else (float(el.attrib['rx']), float(el.attrib['ry']))
            if min(rx, ry) <= 0:
                raise ValueError('ellipse needs positive radii')
            d = f'M{x-rx} {y}a{rx} {ry} 0 1 1 {2*rx} 0a{rx} {ry} 0 1 1 {-2*rx} 0Z'
        ink = parse_ink(d, color, rule)
        if ink.path:
            inks.append(ink)

    visit(root, '#000000', 'nonzero')
    if not inks:
        raise ValueError('SVG contains no printable filled paths')
    return view, inks

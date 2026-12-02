"""Convex integer-lattice tilings, normalized to counterclockwise corners."""
import hashlib
import json
import re
from itertools import combinations
from math import gcd


def edges(poly):
    return zip(poly, poly[1:] + poly[:1])


def turn(a, b, c):
    return (b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0])


def area2(poly):
    return sum(a[0]*b[1] - a[1]*b[0] for a, b in edges(poly))


def hull(points):
    pts = sorted(set(points))
    def chain(sequence):
        out = []
        for p in sequence:
            while len(out) >= 2 and turn(out[-2], out[-1], p) <= 0:
                out.pop()
            out.append(p)
        return out
    return tuple(chain(pts)[:-1] + chain(reversed(pts))[:-1])


def polygon(raw, name):
    if not isinstance(raw, list) or not 3 <= len(raw) <= 65:
        raise ValueError(f'{name}: expected 3 to 64 vertices, optionally closed')
    pts = []
    for xy in raw:
        if (not isinstance(xy, list) or len(xy) != 2 or
                any(type(c) is not int or abs(c) > 1000000 for c in xy)):
            raise ValueError(f'{name}: coordinates must be integers of magnitude <= 1000000')
        pts.append(tuple(xy))
    if pts[-1] == pts[0]:
        pts.pop()
    if not 3 <= len(pts) <= 64 or len(set(pts)) != len(pts):
        raise ValueError(f'{name}: wrong vertex count or repeated vertex')
    sign = area2(pts)
    if sign == 0:
        raise ValueError(f'{name}: zero area or crossing boundary')
    if sign < 0:
        pts.reverse()
    corners = hull(pts)
    for a, b in edges(pts):
        if any(turn(a,b,p) < 0 for p in pts):
            raise ValueError(f'{name}: vertices must follow a simple convex perimeter')
    # A reordered ring can traverse the same hull multiple times using distinct
    # collinear points. Both the supporting-edge checks and area must agree.
    if area2(pts) != area2(corners):
        raise ValueError(f'{name}: perimeter does not wind exactly once')
    return corners


def line(a, b):
    x, y = b[1]-a[1], a[0]-b[0]
    d = gcd(abs(x), abs(y))
    if x < 0 or (x == 0 and y < 0):
        d = -d
    x, y = x//d, y//d
    return x, y, -(x*a[0] + y*a[1])


def value(l, p):
    return l[0]*p[0] + l[1]*p[1] + l[2]


def disjoint_interiors(p, q):
    return any(all(turn(a,b,v) <= 0 for v in other)
               for source, other in ((p,q), (q,p)) for a,b in edges(source))


def block(raw):
    if not isinstance(raw, dict) or set(raw) != {'boundary', 'pieces'}:
        raise ValueError('a block contains boundary and pieces')
    outline = polygon(raw['boundary'], 'boundary')
    items = raw['pieces']
    if not isinstance(items, dict) or not 1 <= len(items) <= 64:
        raise ValueError('pieces must map 1 to 64 piece IDs to perimeters')
    if any(not isinstance(k,str) or not re.fullmatch('[A-Za-z][A-Za-z0-9_-]{0,15}', k)
           for k in items):
        raise ValueError('piece ID must begin with an ASCII letter and have at most 16 letters, digits, _ or -')
    pieces = {k:polygon(items[k], k) for k in sorted(items)}
    for k, p in pieces.items():
        if any(turn(a,b,v) < 0 for a,b in edges(outline) for v in p):
            raise ValueError(f'{k}: extends outside boundary')
    for a,b in combinations(pieces,2):
        if not disjoint_interiors(pieces[a], pieces[b]):
            raise ValueError(f'{a} overlaps {b}')
    if sum(map(area2, pieces.values())) != area2(outline):
        raise ValueError('gap: pieces do not cover the full boundary')
    return outline, pieces


def identity(outline, pieces):
    data = json.dumps([outline,pieces],sort_keys=True,separators=(',', ':'))
    return hashlib.sha256(data.encode('ascii')).hexdigest()

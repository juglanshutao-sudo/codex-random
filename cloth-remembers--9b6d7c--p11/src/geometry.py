"""Millimetre geometry in the observer's coordinates (origin at upper left)."""
from dataclasses import dataclass
from itertools import combinations
import json
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree


@dataclass
class Stroke:
    name: str
    sign: int
    width: float
    points: np.ndarray


def finite(value):
    a = np.asarray(value, dtype=float)
    if not np.isfinite(a).all():
        raise ValueError('Coordinates and dimensions must be finite')
    return a


def centreline(item):
    if ('arc' in item) == ('bezier' in item):
        raise ValueError('Each stroke needs one arc or one Bezier')
    if 'arc' in item:
        cx, cy, rx, ry, angle, start, end, phase = finite(item['arc'])
        if min(rx, ry) <= 0 or not 0 < end-start < 360:
            raise ValueError('Use a positive radius and an open arc under 360 degrees')
        t = np.radians(np.linspace(start, end, max(24, int((end-start)*1.5))))
        wobble = 1 + .019*np.sin(3*t+phase) + .012*np.cos(5*t-phase)
        xy = np.stack([rx*np.cos(t)*wobble, ry*np.sin(t)*wobble], axis=1)
        a = np.radians(angle)
        return xy @ np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]]) + [cx, cy]
    anchors = finite(item['bezier'])
    if anchors.ndim != 2 or anchors.shape[1] != 2 or len(anchors)<4 or (len(anchors)-1)%3:
        raise ValueError('Cubic Bezier expects 1 + 3n pairs of coordinates')
    pieces = []
    for i in range(0, len(anchors)-1, 3):
        a,b,c,d = anchors[i:i+4]
        count = max(12, int(np.linalg.norm(np.diff([a,b,c,d],axis=0),axis=1).sum()*6))
        t = np.linspace(0,1,count)[:,None]
        part = (1-t)**3*a + 3*(1-t)**2*t*b + 3*(1-t)*t**2*c + t**3*d
        pieces.append(part if i == 0 else part[1:])
    return np.concatenate(pieces)


def outline(stroke, radius):
    """Smooth constant-width offset with concentric semicircular end caps."""
    p = stroke.points
    tangent = np.gradient(p, axis=0)
    theta = np.arctan2(tangent[:,1], tangent[:,0])
    normal = np.stack([-np.sin(theta), np.cos(theta)], axis=1)
    def cap(point, angle):
        a = np.linspace(angle, angle-np.pi, 23)[1:-1]
        return point + radius*np.stack([np.cos(a),np.sin(a)],axis=1)
    return np.vstack([p+radius*normal, cap(p[-1],theta[-1]+np.pi/2),
                      (p-radius*normal)[::-1], cap(p[0],theta[0]-np.pi/2)])


def load(path, size, paper):
    data = json.loads(Path(path).read_text())
    size = finite(size)
    if size.shape != (2,) or np.any(size < [120,90]) or np.any(size > [182,170]):
        raise ValueError('Printable art must fit in 120–182 × 90–170 mm')
    if not .10 <= paper <= .45:
        raise ValueError('Supported paper thickness: 0.10–0.45 mm')
    gap = paper + .12  # per edge; includes manual assembly allowance
    model = finite(data['size_mm'])
    if model.shape != (2,) or np.any(model <= 0):
        raise ValueError('Invalid source size')
    scale = size/model
    works = []
    for item in data['works']:
        strokes = []
        for row in item['strokes']:
            w = float(finite(row['width']))
            if not 1.5 <= w <= 5 or row['sign'] not in (-1,1):
                raise ValueError('Width must be 1.5–5 mm and sign must be +1 or -1')
            p = centreline(row)*scale
            if np.any(np.linalg.norm(np.diff(p,axis=0),axis=1) < 1e-6):
                raise ValueError('Degenerate centreline')
            if np.any(p < w/2 + gap + 1) or np.any(p > size-w/2-gap-1):
                raise ValueError('Stroke collides with paper edge')
            strokes.append(Stroke(row['id'],row['sign'],w,p))
        if not strokes or len({s.name for s in strokes}) != len(strokes):
            raise ValueError('Empty work or duplicate stroke ID')
        clearance, pair = float('inf'), ()
        for a,b in combinations(strokes,2):
            separation = cKDTree(a.points).query(b.points)[0].min()
            # Largest combined footprint on either face.
            added = gap * (2 if a.sign == b.sign else 1)
            edge = separation - (a.width+b.width)/2 - added
            if edge < clearance:
                clearance, pair = edge, (a.name,b.name)
        if clearance < .85:
            raise ValueError(f'{item["id"]}: less than 0.85 mm web between {pair} ({clearance:.2f})')
        works.append((item,strokes,clearance,pair))
    if [w[0]['id'] for w in works] != ['01','02','03','04']:
        raise ValueError('Edition expects 01, 02, 03 and coupon 04')
    return works, gap

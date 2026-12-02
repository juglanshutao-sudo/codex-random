"""Finite crop of the dual of a regular five-family multigrid."""
import math
from dataclasses import dataclass
from itertools import combinations

STAR = tuple(complex(math.cos(2*math.pi*i/5), math.sin(2*math.pi*i/5)) for i in range(5))
JITTER = (.317, -.811, .109, .563, -.178)


def dot(a, b):
    return a.real*b.real + a.imag*b.imag


def cross(a, b):
    return a.real*b.imag - a.imag*b.real


def area(points):
    if len(points) < 3:
        return 0.
    # Local coordinates keep very small edge slivers numerically stable.
    a = points[0]
    return abs(sum(cross(b-a, c-a) for b, c in zip(points[1:], points[2:]))) / 2


def clip(points, width, height):
    """Clip a convex polygon to the positive rectangle; return the actual outline."""
    for normal, limit in ((-1, 0), (1, width), (-1j, 0), (1j, height)):
        cut = []
        for a, b in zip(points, points[1:]+points[:1]):
            da, db = dot(a, normal)-limit, dot(b, normal)-limit
            if da <= 0:
                cut.append(a)
            if (da < 0 < db) or (db < 0 < da):
                cut.append(a+(b-a)*(da/(da-db)))
        points = cut
    return points


class Singular(ValueError):
    """Three lines pass through a numerically indistinguishable vertex."""


@dataclass(frozen=True)
class Tile:
    i: int
    j: int
    n: int
    m: int
    base: tuple
    corners: tuple
    visible: float

    @property
    def key(self):
        return f'f{self.i}-{self.n}_f{self.j}-{self.m}'

    @property
    def thick(self):
        return self.j-self.i in (1, 4)


def patch(offsets, center, width, height, edge, padding=0.):
    """Paper coordinates in mm. Positive world y points down on the sheet."""
    # sum u_k u_k^T = 5I/2. Rounding five strip coordinates moves their
    # projected sum by at most 5 edges anywhere in the intersecting tile.
    mid = (center - sum(g*u for g,u in zip(offsets, STAR))) / 2.5
    radius = (math.hypot(width+2*padding,height+2*padding)/(2*edge)+5.000001)/2.5
    ranges = []
    for u, phase in zip(STAR, offsets):
        h = dot(mid,u)+phase
        ranges.append(range(math.ceil(h-radius),math.floor(h+radius)+1))
    tiles = []
    page_center = complex(width,height)/2
    for i,j in combinations(range(5),2):
        u,v = STAR[i],STAR[j]
        det = cross(u,v)
        for n in ranges[i]:
            for m in ranges[j]:
                a,b = n-offsets[i], m-offsets[j]
                meet = complex(a*v.imag-u.imag*b, u.real*b-a*v.real)/det
                if abs(meet-mid) > radius:
                    continue
                values = [dot(meet,w)+phase for w,phase in zip(STAR, offsets)]
                for k,z in enumerate(values):
                    if k not in (i,j) and abs(z-round(z)) < 1e-9:
                        raise Singular(f'families {i}, {j}, {k} meet near lines {n}, {m}; use --resolve')
                base = [math.floor(z) for z in values]
                base[i],base[j] = n-1,m-1
                origin = sum(d*w for d,w in zip(base,STAR))
                corners = tuple((z-center)*edge+page_center for z in (origin,origin+u,origin+u+v,origin+v))
                visible = area(clip(list(corners), width,height))
                covers = visible > 1e-10
                if padding and not covers:
                    outside = [z+complex(padding,padding) for z in corners]
                    covers = area(clip(outside,width+2*padding,height+2*padding)) > 1e-10
                if covers:
                    tiles.append(Tile(i,j,n,m,tuple(base),corners,visible))
    return tiles


def make_patch(offsets, center, width, height, edge, resolve=False, padding=0.):
    for shift in (0., 1e-5, 1e-4, 1e-3):
        effective = tuple(g+shift*h for g,h in zip(offsets,JITTER))
        try:
            return patch(effective,center,width,height,edge,padding), effective, shift
        except Singular:
            if not resolve or shift == 1e-3:
                raise

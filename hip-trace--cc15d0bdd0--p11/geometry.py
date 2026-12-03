"""Exact plan predicates and clipping; orthonormal coordinates in each roof."""
from decimal import Decimal
from fractions import Fraction
from math import atan2, degrees, hypot


class ModelError(ValueError):
    pass


def vector(value, size, label, limit):
    if not isinstance(value, list) or len(value) != size:
        raise ModelError(f'{label} requires {size} numeric entries.')
    for n in value:
        if type(n) not in (int, Decimal, float) or not (-limit <= n <= limit):
            raise ModelError(f'{label}: expected finite numbers within ±{limit}.')
        if isinstance(n, Decimal) and n and n.as_tuple().exponent < -12:
            raise ModelError(f'{label}: use at most 12 decimal places.')
    return tuple(Fraction(str(n)) for n in value)


def edges(points):
    return zip(points, points[1:] + points[:1])


def turn(a, b, p):
    return (b[0]-a[0])*(p[1]-a[1]) - (b[1]-a[1])*(p[0]-a[0])


def boundary(spec):
    if not isinstance(spec, list) or not 3 <= len(spec) <= 128:
        raise ModelError('boundary requires 3–128 ordered convex vertices.')
    poly = [vector(row, 2, 'boundary point (mm)', 1_000_000) for row in spec]
    if len(set(poly)) != len(poly):
        raise ModelError('Repeated boundary vertex. Omit the closing copy of the first vertex.')
    if turn(*poly[:3]) < 0:
        poly.reverse()
    # Every non-edge vertex must lie strictly left of every directed edge.
    for a, b in edges(poly):
        if any(turn(a,b,p) <= 0 for p in poly if p not in (a,b)):
            raise ModelError('boundary must be ordered and strictly convex. Remove crossings or collinear vertices.')
    return poly


def height(coeff, p):
    a, b, c = coeff
    return a*p[0] + b*p[1] + c


def clip(poly, values, sign):
    result = []
    for (p,q), (h,k) in zip(edges(poly), edges(values)):
        if sign*h >= 0:
            result.append(p)
        if h*k < 0:
            f = h/(h-k)
            result.append(tuple(i+f*(j-i) for i,j in zip(p,q)))
    return result


def sub(q, p):
    return tuple(float(b-a) for b,a in zip(q,p))


def unit(v):
    n = hypot(*v)
    return tuple(x/n for x in v)


def cross(a,b):
    return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def solve(spec):
    if not isinstance(spec, dict):
        raise ModelError('Input must be a JSON object.')
    poly = boundary(spec.get('boundary'))
    planes = spec.get('planes')
    if not isinstance(planes, list) or len(planes) != 2:
        raise ModelError('planes must contain exactly two [a,b,c] arrays for z=ax+by+c.')
    planes = [vector(row,3,'plane [a,b,c]',1_000_000) for row in planes]
    scale = float(vector([spec.get('scale')],1,'scale denominator',1_000_000)[0])
    if scale <= 0:
        raise ModelError('scale must be positive (25 means 1:25).')
    envelope = spec.get('envelope','lower')
    if envelope not in ('lower','upper'):
        raise ModelError('envelope must be lower or upper.')
    delta = tuple(a-b for a,b in zip(*planes))
    if delta[:2] == (0,0):
        if delta[2]:
            raise ModelError('Parallel planes at different heights. Change at least one slope.')
        raise ModelError('Coincident planes: infinitely many common lines. Change at least one slope.')
    values = [height(delta,p) for p in poly]
    if min(values) >= 0 or max(values) <= 0:
        count = values.count(0)
        if count >= 2:
            raise ModelError('Intersection follows a boundary edge; one face has zero area.')
        if count:
            raise ModelError('Only one corner touches; the in-bound seam has zero length.')
        raise ModelError('Intersection lies outside the footprint. Change the height offsets or boundary.')
    polarity = -1 if envelope == 'lower' else 1
    halves = [clip(poly,values,polarity), clip(poly,values,-polarity)]
    start,end = sorted(set(halves[0]).intersection(halves[1]))
    p,q = (xy + (height(planes[0],xy),) for xy in (start,end))
    u = unit(sub(q,p))
    normals = [unit((-float(a),-float(b),1)) for a,b,c in planes]
    panels = []
    for name, coeff, half, n in zip('AB',planes,halves,normals):
        v = unit(cross(n,u))
        xyz = [xy+(height(coeff,xy),) for xy in half]
        xy = [(dot(sub(point,p),u)/scale, -dot(sub(point,p),v)/scale) for point in xyz]
        panels.append(dict(id=name, xyz_mm=[[float(x) for x in point] for point in xyz],
                           flat_mm=xy, seam_indices=[half.index(start),half.index(end)],
                           pitch_deg=degrees(atan2(hypot(float(coeff[0]),float(coeff[1])),1))))
    bend = degrees(atan2(hypot(*cross(*normals)),dot(*normals)))
    return dict(scale=scale,envelope=envelope,
                seam_xyz_mm=[[float(x) for x in point] for point in (p,q)],
                true_mm=hypot(*sub(q,p)), plan_mm=hypot(*sub(end,start)),
                bend_from_flat_deg=bend, panels=panels)

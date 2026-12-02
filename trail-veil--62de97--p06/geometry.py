"""Clip minor great-circle arcs on a sphere. Distances are metres."""
from math import atan2, asin, sin, cos, sqrt, radians, degrees, pi, hypot

EARTH = 6371008.8
GUARD = 5.0  # keep the boundary outside even after writing decimal coordinates


def dot(a, b):
    return sum(x*y for x, y in zip(a, b))


def cross(a, b):
    x, y, z = a
    u, v, w = b
    return y*w-z*v, z*u-x*w, x*v-y*u


def unit(v):
    length = hypot(*v)
    return tuple(x/length for x in v)


def vec(point):
    lat, lon = map(radians, point)
    return cos(lat)*cos(lon), cos(lat)*sin(lon), sin(lat)


def distance(a, b):
    return EARTH * atan2(hypot(*cross(a, b)), dot(a, b))


def coordinate(point):
    x, y, z = point
    return degrees(atan2(z, hypot(x, y))), degrees(atan2(y, x))


class Zone:
    def __init__(self, lat, lon, radius):
        if not (-90 <= lat <= 90 and -180 <= lon <= 180 and 0 < radius <= 1_000_000):
            raise ValueError("zone outside supported coordinate or radius range")
        self.center = vec((lat, lon))
        self.radius = radius

    def visible(self, point):
        return distance(vec(point), self.center) > self.radius + GUARD


def clip(start, end, zones):
    """Return visible fragments with endpoints, in source order."""
    a, b = vec(start), vec(end)
    normal = cross(a, b)
    sweep = atan2(hypot(*normal), dot(a, b))
    if pi - sweep < 1e-8:
        raise ValueError("ambiguous near-antipodal track edge")
    if sweep < 1e-13:
        return [(start, end)] if all(z.visible(p) for z in zones for p in (start, end)) else []
    n = unit(normal)
    forward = cross(n, a)
    lost = []
    for zone in zones:
        c = zone.center
        # Great-circle cross-track distance and along-track position of closest approach.
        h = atan2(abs(dot(c, n)), hypot(dot(c, a), dot(c, forward)))
        r = (zone.radius + GUARD) / EARTH
        if h > r:
            continue
        # cos(r) = cos(h) cos(halfwidth); half-angle form is stable for small zones.
        sin_half_sq = (sin(r/2)**2 - sin(h/2)**2) / cos(h)
        half = 2 * asin(sqrt(max(0.0, min(1.0, sin_half_sq))))
        center = atan2(dot(c, forward), dot(c, a))
        for offset in (-2*pi, 0, 2*pi):
            lo, hi = max(0., center+offset-half), min(sweep, center+offset+half)
            if lo <= hi:
                lost.append((lo, hi))

    def at(t):
        if t == 0:
            return start
        if t == sweep:
            return end
        return coordinate(tuple(x*cos(t)+y*sin(t) for x,y in zip(a, forward)))

    result = []
    cursor = 0.
    for lo, hi in sorted(lost):
        if cursor < lo:
            result.append((at(cursor), at(lo)))
        cursor = max(cursor, hi)
    if cursor < sweep:
        result.append((at(cursor), end))
    return result

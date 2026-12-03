"""Exact edge coordinates for IIIF's crop, size, mirror, rotate, and paint operations."""
from dataclasses import dataclass
from fractions import Fraction
from math import ceil, floor


class Pending(ValueError):
    """This page or line needs the registrar's attention."""


def number(value):
    if isinstance(value, bool):
        raise Pending("boolean coordinate")
    try:
        return Fraction(str(value))
    except (ValueError, ZeroDivisionError) as exc:
        raise Pending(f"invalid coordinate {value!r}") from exc


def vector(value, length):
    if not isinstance(value, (list, tuple)) or len(value) != length:
        raise Pending(f"expected {length} coordinates")
    return tuple(number(item) for item in value)


def size(value):
    w, h = vector(value, 2)
    if min(w, h) <= 0:
        raise Pending("width and height must be positive")
    return w, h


def box(value):
    x, y, w, h = vector(value, 4)
    size((w, h))
    return x, y, x + w, y + h


def intersect(a, b):
    l, t, r, d = max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])
    return (l, t, r, d) if l < r and t < d else None


@dataclass(frozen=True)
class Mapping:
    source: tuple
    crop: tuple
    resized: tuple
    mirror: bool
    turn: int
    paint: tuple
    canvas: tuple

    @classmethod
    def create(cls, config, canvas, paint):
        sw, sh = size(config.get("source"))
        region = box(config.get("crop", [0, 0, sw, sh]))
        if intersect(region, (0, 0, sw, sh)) != region:
            raise Pending("crop outside source")
        l, t, r, d = region
        resized = size(config.get("resized", [r-l, d-t]))
        turn, mirror = config.get("clockwise", 0), config.get("mirror", False)
        if type(turn) is not int or turn not in (0, 90, 180, 270):
            raise Pending("only clockwise 0, 90, 180 or 270 degrees supported")
        if type(mirror) is not bool:
            raise Pending("mirror must be boolean")
        if any(q.denominator != 1 for q in (sw, sh, *region, *resized)):
            raise Pending("source, crop and resized use integer image pixels")
        return cls((sw, sh), region, resized, mirror, turn, box(paint), size(canvas))

    @property
    def rotated_size(self):
        return self.resized[::-1] if self.turn in (90, 270) else self.resized

    def point(self, x, y):
        l, t, r, d = self.crop
        w, h = self.resized
        u, v = (x-l)*w/(r-l), (y-t)*h/(d-t)
        if self.mirror:
            u = w-u
        if self.turn == 90:
            u, v = h-v, u
        elif self.turn == 180:
            u, v = w-u, h-v
        elif self.turn == 270:
            u, v = v, w-u
        pw, ph = self.rotated_size
        left, top, right, bottom = self.paint
        return left+u*(right-left)/pw, top+v*(bottom-top)/ph

    def project(self, rect):
        events = []
        raw = box(rect)
        if intersect(raw, (0, 0, *self.source)) != raw:
            events.append("source_bounds")
        clipped = intersect(raw, self.crop)
        if clipped is None:
            return None, events+["outside_crop"]
        if clipped != raw:
            events.append("partial_crop")
        l, t, r, d = clipped
        corners = [self.point(x, y) for x in (l, r) for y in (t, d)]
        xs, ys = zip(*corners)
        placed = min(xs), min(ys), max(xs), max(ys)
        visible = intersect(placed, (0, 0, *self.canvas))
        if visible is None:
            return None, events+["outside_canvas"]
        if visible != placed:
            events.append("partial_canvas")
        l, t, r, d = visible
        return [floor(l), floor(t), ceil(r)-floor(l), ceil(d)-floor(t)], events

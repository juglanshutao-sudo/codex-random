"""Bounds in WGS84; integer rectangles inclusive, in XYZ order."""
from dataclasses import dataclass
import math


def latitude(edge, n):
    return math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * edge / n))))


LIMIT = latitude(0, 1)


def longitude(edge, n):
    return 360 * edge / n - 180


def bounds(z, x0, x1, y0, y1):
    n = 1 << z
    return [longitude(x0, n), latitude(y1 + 1, n),
            longitude(x1 + 1, n), latitude(y0, n)]


def edge_index(n, coordinate, edge_at, strict):
    """First increasing edge > coordinate (strict) or >= coordinate."""
    lo, hi = 0, n + 1
    while lo < hi:
        mid = (lo + hi) // 2
        value = edge_at(mid, n)
        if value < coordinate or (strict and value == coordinate):
            lo = mid + 1
        else:
            hi = mid
    return lo


@dataclass(frozen=True)
class Window:
    x0: int
    x1: int
    y0: int
    y1: int

    @property
    def height(self):
        return self.y1 - self.y0 + 1

    @property
    def size(self):
        return (self.x1 - self.x0 + 1) * self.height

    def offset(self, x, y):
        # Follow (tile_column ASC, tile_row ASC), the usual MBTiles index.
        return (x - self.x0) * self.height + self.y1 - y

    def gap(self, start, stop):
        """Cover missing offsets [start,stop) with at most three rectangles."""
        if start == stop:
            return
        col, first = divmod(start, self.height)
        end_col, last = divmod(stop - 1, self.height)
        col += self.x0
        end_col += self.x0
        if col == end_col:
            yield Window(col, col, self.y1 - last, self.y1 - first)
            return
        if first:
            yield Window(col, col, self.y0, self.y1 - first)
            col += 1
        full_end = end_col if last == self.height - 1 else end_col - 1
        if col <= full_end:
            yield Window(col, full_end, self.y0, self.y1)
        if full_end < end_col:
            yield Window(end_col, end_col, self.y1 - last, self.y1)


def windows(z, bbox):
    w, s, e, north = bbox
    if not 0 <= z <= 30:
        raise ValueError("zoom must be between 0 and 30")
    if not (-180 <= w <= 180 and -180 <= e <= 180 and -90 <= s < north <= 90):
        raise ValueError("invalid WGS84 bbox")
    if w == e or (w == 180 and e == -180):
        raise ValueError("zero-width bbox")
    s, north = max(s, -LIMIT), min(north, LIMIT)
    if s >= north:
        raise ValueError("bbox outside Web Mercator latitude domain")
    n = 1 << z

    def southward(k, count):
        return -latitude(k, count)

    y0 = edge_index(n, -north, southward, True) - 1
    y1 = edge_index(n, -s, southward, False) - 1
    arcs = [(w, e)] if w < e else [(-180, e), (w, 180)]
    result = []
    for left, right in arcs:
        if left >= right:
            continue
        x0 = edge_index(n, left, longitude, True) - 1
        x1 = edge_index(n, right, longitude, False) - 1
        if result and result[-1].x1 + 1 >= x0:
            x0 = result.pop().x0
        result.append(Window(x0, x1, y0, y1))
    return result

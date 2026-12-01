"""Linear referencing in a local metric plane. Coordinates are (latitude, longitude)."""
from dataclasses import dataclass
from math import cos, hypot, radians, sqrt

RADIUS = 6371008.8


@dataclass(frozen=True)
class Position:
    along: float
    error: float
    segment: int
    fraction: float


class Path:
    def __init__(self, coordinates):
        if len(coordinates) < 2:
            raise ValueError("shape needs at least two points")
        self.lat0 = sum(p[0] for p in coordinates) / len(coordinates)
        self.lon0 = coordinates[0][1]
        if abs(self.lat0) > 85:
            raise ValueError("polar shapes outside local projection scope")
        points = [self.project(p) for p in coordinates]
        if any(hypot(x, y) > 150000 for x, y in points):
            raise ValueError("shape exceeds 150 km local projection radius")
        self.segments = []
        self.length = 0.
        self.chain = [0.]
        for index, ((x, y), (u, v)) in enumerate(zip(points, points[1:])):
            dx, dy = u - x, v - y
            length = hypot(dx, dy)
            if length:
                self.segments.append((index, x, y, dx, dy, length, self.length))
            self.length += length
            self.chain.append(self.length)
        if not self.segments:
            raise ValueError("shape has no positive-length segments")

    def project(self, point):
        lat, lon = point
        dlon = (lon - self.lon0 + 180) % 360 - 180
        return (RADIUS * radians(dlon) * cos(radians(self.lat0)),
                RADIUS * radians(lat - self.lat0))

    def candidates(self, point):
        px, py = self.project(point)
        result = []
        for i, x, y, dx, dy, length, start in self.segments:
            t = ((px - x) * dx + (py - y) * dy) / length**2
            for v in sorted({0., max(0., min(1., t)), 1.}):
                along = start + v * length
                if result and result[-1].along == along:
                    continue
                result.append(Position(along, hypot(px-x-v*dx, py-y-v*dy), i, v))
        return result


def fit(path, coordinates):
    """Prefix-minimum dynamic program over ordered projections and endpoints."""
    levels = [path.candidates(point) for point in coordinates]
    nearest = [min(level, key=lambda p: p.error) for level in levels]
    if all(a.along <= b.along for a, b in zip(nearest, nearest[1:])):
        return nearest, nearest
    costs = [p.error**2 for p in levels[0]]
    parents = []
    for before, after in zip(levels, levels[1:]):
        index, best = 0, 0
        prev, new = [], []
        for current in after:
            while index < len(before) and before[index].along <= current.along:
                if costs[index] < costs[best]:
                    best = index
                index += 1
            new.append(costs[best] + current.error**2)
            prev.append(best)
        costs = new
        parents.append(prev)
    index = min(range(len(costs)), key=costs.__getitem__)
    selected = [levels[-1][index]]
    for level, links in zip(reversed(levels[:-1]), reversed(parents)):
        index = links[index]
        selected.append(level[index])
    return nearest, selected[::-1]

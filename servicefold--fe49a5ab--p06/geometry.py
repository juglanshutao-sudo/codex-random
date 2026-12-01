"""Linear referencing in a local metric plane. Coordinates are (latitude, longitude)."""
from bisect import bisect_left
from dataclasses import dataclass
from math import cos, hypot, inf, radians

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
        self.points = points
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

    def point_at(self, distance):
        i = bisect_left(self.chain, distance)
        if i == len(self.chain):
            return self.points[-1]
        if self.chain[i] == distance or i == 0:
            return self.points[i]
        t = (distance - self.chain[i-1]) / (self.chain[i] - self.chain[i-1])
        x,y = self.points[i-1]
        u,v = self.points[i]
        return x + t*(u-x), y + t*(v-y)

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


def bounded(mean, length):
    return max(0., min(mean, length))


def append_pool(pools, target, length):
    """Append one unconstrained along-segment coordinate to bounded isotonic LS."""
    mean, count, scatter = target, 1, 0.
    removed_cost = 0.
    while pools and pools[-1][0] > mean:
        old_mean, old_count, old_scatter, old_cost = pools.pop()
        delta = mean - old_mean
        n = count + old_count
        scatter += old_scatter + delta**2 * count * old_count / n
        mean = old_mean + delta * count / n
        count = n
        removed_cost += old_cost
    cost = scatter + count * (mean - bounded(mean, length))**2
    pools.append((mean, count, scatter, cost))
    return cost - removed_cost


def on_segment(segment, xy):
    _, x, y, dx, dy, length, _ = segment
    ux, uy = dx/length, dy/length
    return [((px-x)*ux + (py-y)*uy, (px-x)*uy - (py-y)*ux)
            for px, py in xy]


def continuous_fit(path, xy, nearest, budget):
    """Partition visits by segment; each contiguous group's exact fit is isotonic."""
    n = len(xy)
    costs = [0.] + [inf] * n
    links = []
    for segment in path.segments:
        length = segment[5]
        local = on_segment(segment, xy)
        current = costs.copy()  # no stop assigned to this segment
        parent = list(range(n+1))
        eligible = [cross**2 + (raw-bounded(raw, length))**2 <= near.error**2 + budget
                    for (raw,cross), near in zip(local,nearest)]
        for start in range(n):
            if costs[start] == inf or not eligible[start]:
                continue
            pools = []
            group_cost = 0.
            for end in range(start,n):
                if not eligible[end]:
                    break
                raw, cross = local[end]
                group_cost += cross**2 + append_pool(pools, raw, length)
                total = costs[start] + group_cost
                if total < current[end+1]:
                    current[end+1] = total
                    parent[end+1] = start
        costs = current
        links.append(parent)

    end = n
    placed = []
    for segment, parent in zip(reversed(path.segments),reversed(links)):
        start = parent[end]
        if start == end:
            continue
        index, _, _, _, _, length, chain = segment
        local = on_segment(segment, xy[start:end])
        pools = []
        for raw, _ in local:
            append_pool(pools, raw, length)
        distances = [bounded(mean,length) for mean,count,_,_ in pools for _ in range(count)]
        group = [Position(chain+distance, hypot(raw-distance,cross),index,distance/length)
                 for (raw,cross), distance in zip(local,distances)]
        placed.extend(reversed(group))
        end = start
    if end:
        raise ArithmeticError("failed to recover a feasible ordered path")
    return placed[::-1]


def fit(path, coordinates):
    nearest = []
    # The greedy feasible sequence gives an upper bound for pruning. Keep only
    # the current visit's candidates so large shapes do not retain all pairs.
    bound = 0.
    previous = 0.
    for point in coordinates:
        level = path.candidates(point)
        near = min(level, key=lambda p: p.error)
        nearest.append(near)
        if near.along >= previous:
            choice = near
        else:
            choice = min((p for p in level if p.along >= previous), key=lambda p: p.error)
        bound += max(0., choice.error**2 - near.error**2)
        previous = choice.along
    if all(a.along <= b.along for a, b in zip(nearest, nearest[1:])):
        return nearest, nearest
    # Allow roundoff between equivalent dot-product and Cartesian distances.
    slack = 1e-6 + 1e-12 * (bound + sum(p.error**2 for p in nearest))
    return nearest, continuous_fit(path, [path.project(p) for p in coordinates], nearest, bound+slack)

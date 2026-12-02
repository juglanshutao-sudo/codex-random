"""Hydrostatics of one closed prismatic section. Distances in metres, areas in m²."""
from dataclasses import dataclass
from math import cos, fsum, radians, sin, ulp


def edges(ring):
    return zip(ring, ring[1:] + ring[:1])


def moments(ring):
    """Unsigned area and centroid; opposite waterline bridges cancel in the sum."""
    if len(ring) < 3:
        return 0.0, (0.0, 0.0)
    x0, z0 = ring[0]
    local = [(x - x0, z - z0) for x, z in ring]
    products = [x * v - z * u for (x, z), (u, v) in edges(local)]
    twice = fsum(products)
    if twice == 0.0:
        return 0.0, (0.0, 0.0)
    mx = fsum((a[0] + b[0]) * k for (a, b), k in zip(edges(local), products))
    mz = fsum((a[1] + b[1]) * k for (a, b), k in zip(edges(local), products))
    return abs(twice) / 2.0, (x0 + mx / (3 * twice), z0 + mz / (3 * twice))


def at_level(a, b, level):
    if abs(level - a[1]) > abs(level - b[1]):
        a, b = b, a
    fraction = (level - a[1]) / (b[1] - a[1])
    return a[0] + fraction * (b[0] - a[0]), level


def clip(ring, level):
    wet = []
    for a, b in edges(ring):
        if (a[1] <= level) != (b[1] <= level):
            wet.append(at_level(a, b, level))
        if b[1] <= level:
            wet.append(b)
    return wet


def water_spans(ring, level):
    """Closed hull intersection with a horizontal line, ignoring isolated tangencies."""
    crossings = []
    spans = []
    for a, b in edges(ring):
        if a[1] == b[1] == level:
            spans.append(tuple(sorted((a[0], b[0]))))
        elif (a[1] <= level < b[1]) or (b[1] <= level < a[1]):
            crossings.append(at_level(a, b, level)[0])
    crossings.sort()
    spans.extend(zip(crossings[::2], crossings[1::2]))
    merged = []
    for left, right in sorted(spans):
        if left >= right:
            continue
        if merged and left <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], right))
        else:
            merged.append((left, right))
    return merged


def turn(point, c, s):
    x, z = point
    return x * c + z * s, -x * s + z * c


@dataclass
class State:
    heel: float
    hull: list
    wet: list
    water_z: float
    area: float
    b: tuple
    g: tuple
    gz: float
    spans: list


def solve(points, target, gravity, heel):
    """Positive heel lowers +x. GZ is positive when buoyancy produces CCW torque."""
    c, s = cos(radians(heel)), sin(radians(heel))
    if heel % 90 == 0:
        c, s = round(c), round(s)
    # Measure tiny drafts from the lowest vertex, independently of input order.
    # Compute its projection relative to a fixed nearby point for shifted datums.
    ox, oz = min(points)
    x0, z0 = min(points, key=lambda p: (-(p[0] - ox) * s + (p[1] - oz) * c, p))
    rx, rz = turn((x0, z0), c, s)
    hull = [turn((x - x0, z - z0), c, s) for x, z in points]
    g = turn((gravity[0] - x0, gravity[1] - z0), c, s)
    heights = [p[1] for p in hull]
    low, high = min(heights), max(heights)
    for _ in range(80):
        level = (low + high) / 2
        wet = clip(hull, level)
        area, b = moments(wet)
        if abs(area - target) <= 5e-13 * target or level in (low, high):
            break
        if area < target:
            low = level
        else:
            high = level
    # At a vertex exactly on the surface, the closed waterline may acquire a
    # horizontal shelf. Recover that event when its area matches to roundoff.
    nearest = min(heights, key=lambda h: abs(h - level))
    if abs(nearest - level) <= 1e-11 * (max(heights) - min(heights)):
        event_wet = clip(hull, nearest)
        event_area, event_b = moments(event_wet)
        if abs(event_area - target) <= 32 * ulp(target):
            level, wet, area, b = nearest, event_wet, event_area, event_b
    if abs(area - target) > 1e-9 * target:
        raise ValueError("waterline failed to meet the area tolerance")

    def world(p):
        return p[0] + rx, p[1] + rz

    return State(heel, list(map(world, hull)), list(map(world, wet)), level + rz,
                 area, world(b), world(g), b[0] - g[0],
                 [(left + rx, right + rx) for left, right in water_spans(hull, level)])

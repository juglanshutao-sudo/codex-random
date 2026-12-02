"""Case validation and finite sweep limits for the numerical model."""
from dataclasses import dataclass
from decimal import Decimal
import json
import math
from pathlib import Path

from hydrostatics import edges, moments


def number(value, label):
    if type(value) not in (int, float) or not -1e100 <= value <= 1e100:
        raise ValueError(f"{label} must be a finite number within the numerical range")
    return float(value)


def pair(value, label):
    if not isinstance(value, (tuple, list)) or len(value) != 2:
        raise ValueError(f"{label} must contain two coordinates [x, z]")
    p = tuple(number(v, label) for v in value)
    if max(map(abs, p)) > 10000:
        raise ValueError(f"{label} must use a local datum within ±10000 m")
    return p


def orient(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def on_segment(a, b, c):
    return all(min(u, v) <= w <= max(u, v) for u, v, w in zip(a, b, c))


def intersects(a, b, c, d):
    p, q = orient(a, b, c), orient(a, b, d)
    r, s = orient(c, d, a), orient(c, d, b)
    if (p < 0 < q or q < 0 < p) and (r < 0 < s or s < 0 < r):
        return True
    return any(t == 0 and on_segment(u, v, w) for t, u, v, w in
               [(p, a, b, c), (q, a, b, d), (r, c, d, a), (s, c, d, b)])


def polygon(raw):
    if not isinstance(raw, list) or not 3 <= len(raw) <= 257:
        raise ValueError("section_m needs 3..256 boundary vertices (optional repeat to close)")
    points = [pair(p, "section_m vertex") for p in raw]
    if points[-1] == points[0]:
        points.pop()
    if not 3 <= len(points) <= 256 or len(set(points)) != len(points):
        raise ValueError("section_m needs 3..256 distinct vertices")
    boundary = list(edges(points))
    for i, (a, b) in enumerate(boundary):
        c = points[(i + 2) % len(points)]
        if orient(a, b, c) == 0 and (on_segment(a, b, c) or on_segment(b, c, a)):
            raise ValueError("adjacent section edges double back")
        for j in range(i + 2, len(points)):
            if i == 0 and j == len(points) - 1:
                continue
            if intersects(a, b, *boundary[j]):
                raise ValueError(f"section boundary crosses or touches at edges {i + 1}, {j + 1}")
    size = max(max(axis) - min(axis) for axis in zip(*points))
    area = moments(points)[0]
    if size < 1e-3 or area <= 1e-10 * size ** 2:
        raise ValueError("section is degenerate or too thin for the supported scale")
    return points, area


def angle(value):
    value = number(value, "heel")
    if abs(value) > 180:
        raise ValueError("heel must lie in [-180, 180] degrees")
    return value


def sweep(values):
    if not isinstance(values, (tuple, list)) or len(values) != 3:
        raise ValueError("sweep_deg needs [start, stop, positive step]")
    low, high = (Decimal(str(angle(x))) for x in values[:2])
    step = Decimal(str(number(values[2], "step")))
    if high < low or step <= 0:
        raise ValueError("sweep needs start <= stop and a positive step")
    if high - low > step * 720:
        raise ValueError("sweep exceeds 721 samples")
    count = int((high - low) / step)
    samples = [float(low + i * step) for i in range(count + 1)]
    if samples[-1] < float(high):
        samples.append(float(high))
    if any(a >= b for a, b in zip(samples, samples[1:])):
        raise ValueError("sweep step is below angular floating-point resolution")
    return samples


@dataclass
class Case:
    name: str
    points: list
    target: float
    gravity: tuple
    angles: list
    sweep_spec: tuple
    focus: float


def unique_fields(pairs):
    data = {}
    for key, value in pairs:
        if key in data:
            raise ValueError(f"duplicate JSON field: {key}")
        data[key] = value
    return data


def read_case(path, *, area=None, gravity=None, sweep_deg=None, focus=None):
    path = Path(path)
    if path.stat().st_size > 250000:
        raise ValueError("case must be smaller than 250 kB")
    with path.open(encoding="utf-8") as f:
        data = json.load(f, object_pairs_hook=unique_fields)
    if not isinstance(data, dict):
        raise ValueError("case must be a JSON object")
    fields = {"name", "section_m", "area_m2", "gravity_m", "sweep_deg", "focus_deg"}
    if set(data) != fields:
        raise ValueError(f"case requires exactly these fields: {', '.join(sorted(fields))}")
    name = data["name"]
    if not isinstance(name, str) or not 1 <= len(name.strip()) <= 64 or not name.isprintable():
        raise ValueError("name must contain 1..64 printable characters")
    points, full = polygon(data["section_m"])
    target = number(data["area_m2"] if area is None else area, "area_m2")
    if not 1e-8 < target / full < 1 - 1e-8:
        raise ValueError(f"area_m2 must be inside (0, {full:.10g}), with a 1e-8 fraction margin")
    g = pair(data["gravity_m"] if gravity is None else gravity, "gravity_m")
    sweep_spec = data["sweep_deg"] if sweep_deg is None else sweep_deg
    angles = sweep(sweep_spec)
    focus = angle(data["focus_deg"] if focus is None else focus)
    return Case(name.strip(), points, target, g, angles, tuple(sweep_spec), focus)

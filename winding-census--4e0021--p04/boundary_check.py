"""Independent exact area integral around faces, for one compound polygonal path."""
import argparse
from collections import defaultdict
from fractions import Fraction as F
import json
from pathlib import Path

from geometry import read_contours


def diff(a, b):
    return a[0] - b[0], a[1] - b[1]


def cross(a, b):
    return a[0] * b[1] - a[1] * b[0]


def along(a, d, t):
    return a[0] + d[0] * t, a[1] + d[1] * t


def parameter(d, delta):
    return delta[0] / d[0] if d[0] else delta[1] / d[1]


def intersections(origin, direction, edges):
    """Parameters where an entire line meets an edge, including collinear ends."""
    for a, b in edges:
        side = diff(b, a)
        offset = diff(a, origin)
        det = cross(direction, side)
        if det:
            u = cross(offset, direction) / det
            if 0 <= u <= 1:
                yield cross(offset, side) / det
        elif not cross(offset, direction):
            yield parameter(direction, offset)
            yield parameter(direction, diff(b, origin))


def classify(point, edges):
    # Horizontal ray with half-open vertical vertex rule.
    x, y = point
    count = 0
    for a, b in edges:
        side = cross(diff(b, a), diff((x, y), a))
        if a[1] <= y < b[1] and side > 0:
            count += 1
        if b[1] <= y < a[1] and side < 0:
            count -= 1
    return count


def measure(contours):
    edges = [(p, q) for c in contours for p, q in zip(c, c[1:] + c[:1]) if p != q]
    atoms = set()
    for a, b in edges:
        d = diff(b, a)
        cuts = {F(0), F(1)}
        cuts.update(t for t in intersections(a, d, edges) if 0 < t < 1)
        endpoints = [along(a, d, t) for t in sorted(cuts)]
        for p, q in zip(endpoints, endpoints[1:]):
            atoms.add(tuple(sorted((p, q))))
    totals = defaultdict(F)
    for a, b in sorted(atoms):
        d = diff(b, a)
        center = along(a, d, F(1, 2))
        normal = (-d[1], d[0])
        limits = [abs(t) for t in intersections(center, normal, edges) if t]
        step = min(limits, default=F(1)) / 2
        left = classify(along(center, normal, step), edges)
        right = classify(along(center, normal, -step), edges)
        contribution = cross(a, b) / 2
        totals[left] += contribution
        totals[right] -= contribution
    return {"atoms": len(atoms), "area_by_winding": {
        str(k): str(area) for k, area in sorted(totals.items()) if k and area}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    args = parser.parse_args()
    try:
        result = measure(read_contours(json.loads(args.file.read_text())))
        print(json.dumps(result, indent=2))
    except (ValueError, OSError) as error:
        parser.exit(2, f"boundary-check: {error}\n")


if __name__ == "__main__":
    main()

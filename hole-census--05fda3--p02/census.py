"""Count lattice points in a connected polygonal domain with separated holes."""
import argparse
from dataclasses import dataclass
from fractions import Fraction
import json
from math import gcd
from pathlib import Path
import sys


class DomainError(ValueError):
    """Unsupported input geometry, counts or enumeration budget."""


def edges(ring):
    return list(zip(ring, ring[1:] + ring[:1]))


def turn(a, b, p):
    return (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])


def on_segment(a, b, p):
    return (turn(a, b, p) == 0
            and min(a[0], b[0]) <= p[0] <= max(a[0], b[0])
            and min(a[1], b[1]) <= p[1] <= max(a[1], b[1]))


def segments_meet(a, b, c, d):
    if on_segment(a,b,c) or on_segment(a,b,d) or on_segment(c,d,a) or on_segment(c,d,b):
        return True
    return turn(a,b,c) * turn(a,b,d) < 0 and turn(c,d,a) * turn(c,d,b) < 0


def location(p, segments):
    """1 inside, 0 on boundary, -1 outside, using an exact half-open ray."""
    inside = False
    for a, b in segments:
        if on_segment(a, b, p):
            return 0
        if (a[1] > p[1]) != (b[1] > p[1]):
            if (turn(a, b, p) > 0) == (b[1] > a[1]):
                inside = not inside
    return 1 if inside else -1


def double_area(segments):
    return abs(sum(a[0]*b[1] - b[0]*a[1] for a, b in segments))


def parse_ring(raw, index):
    if not isinstance(raw, list):
        raise DomainError(f"ring {index}: expected a list of vertices")
    ring = []
    for point in raw:
        if not isinstance(point, list) or len(point) != 2 or any(type(v) is not int for v in point):
            raise DomainError(f"ring {index}: vertices must contain two integer coordinates")
        ring.append(tuple(point))
    if len(ring) > 1 and ring[-1] == ring[0]:
        ring.pop()
    if len(ring) < 3 or len(set(ring)) != len(ring):
        raise DomainError(f"ring {index}: requires at least three distinct vertices, no repeats")
    return ring


def validate(raw):
    if not isinstance(raw, list) or not raw:
        raise DomainError("rings must be a nonempty list")
    rings = [parse_ring(item, i) for i, item in enumerate(raw)]
    if sum(map(len, rings)) > 512:
        raise DomainError("vertex budget exceeded (512)")
    outlines = [edges(ring) for ring in rings]
    for i, segments in enumerate(outlines):
        for j, (a, b) in enumerate(segments):
            # Adjacent segments may share only their common endpoint.
            c = segments[(j+1) % len(segments)][1]
            if on_segment(a, b, c) or on_segment(b, c, a):
                raise DomainError(f"ring {i}: adjacent edges overlap")
            for k in range(j+2, len(segments)):
                if j == 0 and k == len(segments)-1:
                    continue
                if segments_meet(a, b, *segments[k]):
                    raise DomainError(f"ring {i}: self-intersection or self-touch")
        if not double_area(segments):
            raise DomainError(f"ring {i}: zero area")
        for k, other in enumerate(outlines[:i]):
            if any(segments_meet(a,b,c,d) for a,b in segments for c,d in other):
                raise DomainError(f"rings {k} and {i}: boundaries touch or cross")
    # Disjoint Jordan curves have a constant relation to each other's interiors.
    depths = [sum(location(ring[0], other) == 1 for j, other in enumerate(outlines) if i != j)
              for i, ring in enumerate(rings)]
    if depths.count(0) != 1:
        raise DomainError(f"expected one outer boundary, found {depths.count(0)}")
    if max(depths) > 1:
        raise DomainError("nested holes or islands exceed depth one")
    shell = depths.index(0)
    return outlines[shell], outlines[:shell] + outlines[shell+1:]


def infer(area, boundary, interior):
    """Only this function sees measurements. Geometry validity is a separate check."""
    area = Fraction(area)
    if area <= 0 or area.denominator > 2 or boundary < 3 or interior < 0:
        raise DomainError("expected positive lattice area, B >= 3 and I >= 0")
    h = 1 + area - interior - Fraction(boundary, 2)
    if h.denominator != 1 or h < 0:
        raise DomainError(f"counts contradict the connected-domain formula (h={h})")
    if boundary < 3 * (h + 1):
        raise DomainError(f"{h+1} separate rings need at least {3*(h+1)} boundary points")
    return int(h)


@dataclass
class Reading:
    area: Fraction
    boundary: int
    interior: int
    rows: list[str]

    def report(self):
        return {"area": str(self.area), "boundary": self.boundary, "interior": self.interior,
                "inferred_holes": infer(self.area, self.boundary, self.interior)}


def measure(raw, draw=False):
    outer, holes = validate(raw)
    outlines = [outer, *holes]
    area = Fraction(double_area(outer) - sum(map(double_area, holes)), 2)
    boundary = sum(gcd(abs(b[0]-a[0]), abs(b[1]-a[1]))
                   for segments in outlines for a,b in segments)
    xs, ys = zip(*(a for a, _ in outer))
    width, height = max(xs)-min(xs)+1, max(ys)-min(ys)+1
    if width*height*sum(map(len, outlines)) > 5_000_000:
        raise DomainError("enumeration budget exceeded (5,000,000 point-edge pairs)")
    if draw and (width > 120 or height > 100):
        raise DomainError("text map exceeds 120 columns or 100 rows")
    interior = boundary_scan = 0
    rows = []
    for y in range(max(ys), min(ys)-1, -1):
        row = []
        for x in range(min(xs), max(xs)+1):
            side = location((x, y), outer)
            mark = {1: "o", 0: "#", -1: "."}[side]
            if side == 1:
                for hole in holes:
                    status = location((x, y), hole)
                    if status != -1:
                        mark = "#" if status == 0 else "~"
                        break
            interior += mark == "o"
            boundary_scan += mark == "#"
            if draw:
                row.append(mark)
        if draw:
            rows.append("".join(row))
    if boundary_scan != boundary:
        raise ArithmeticError("point enumeration and gcd disagree on boundary")
    return Reading(area, boundary, interior, rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    shape = sub.add_parser("shape", help="validate rings, measure and infer")
    shape.add_argument("file", type=Path)
    shape.add_argument("--map", action="store_true", help="draw points from largest y downward")
    counts = sub.add_parser("counts", help="infer conditionally from measurements")
    counts.add_argument("area", help="exact area, e.g. 32 or 3/2")
    counts.add_argument("boundary", type=int)
    counts.add_argument("interior", type=int)
    args = parser.parse_args()
    try:
        if args.action == "counts":
            result = {"conditional_holes": infer(args.area, args.boundary, args.interior),
                      "geometry": "unchecked; assumes one component and separated simple rings"}
            rows = []
        else:
            if args.file.stat().st_size > 1_000_000:
                raise DomainError("input exceeds 1 MB")
            data = json.loads(args.file.read_text(encoding="utf-8"))
            if not isinstance(data, dict) or "rings" not in data:
                raise DomainError("expected an object containing rings")
            reading = measure(data["rings"], args.map)
            result, rows = reading.report(), reading.rows
    except (ValueError, ZeroDivisionError, OSError, RecursionError) as exc:
        parser.exit(2, f"input error: {exc}\n")
    print(json.dumps(result, ensure_ascii=False))
    if rows:
        print(*rows, sep="\n")
        print("# boundary   o strict interior   ~ hole interior   . exterior")


if __name__ == "__main__":
    main()

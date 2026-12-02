"""Measure the open side of an inscribed, triangulated unit cylinder."""
import argparse
import csv
from dataclasses import asdict, dataclass
import math
import sys


@dataclass(frozen=True)
class Measurement:
    n: int
    m: int
    shift: float
    faces: int
    max_edge: float
    area: float
    area_ratio: float
    relative_area_error: float
    angle_max_deg: float
    projected_ratio: float
    formula_ratio: float


def closed_form(n, m, shift):
    """Analytic values from the chord length and signed apex setback."""
    t = math.pi / n
    sag = 2 * math.sin(shift * t) * math.sin((1 - shift) * t)
    slope = m * sag
    polygon = math.sin(t) / t
    return polygon * math.hypot(1, slope), math.degrees(math.atan(slope)), polygon


def sub(a, b):
    return tuple(x - y for x, y in zip(a, b))


def cross(a, b):
    return (a[1]*b[2] - a[2]*b[1],
            a[2]*b[0] - a[0]*b[2],
            a[0]*b[1] - a[1]*b[0])


def point(theta, z):
    return (math.cos(theta), math.sin(theta), z)


def cells(n, m, shift, full):
    """Two positively wound faces per cell. Wrap indices at the closing seam."""
    pitch = math.tau / n
    for band in range(m if full else 1):
        lower_phase = (band * shift % n) * pitch
        upper_phase = ((band+1) * shift % n) * pitch
        z0, z1 = band / m, (band+1) / m
        for j in range(n if full else 1):
            following = (j + 1) % n
            bottom = point(lower_phase + pitch*j, z0)
            bottom_next = point(lower_phase + pitch*following, z0)
            top = point(upper_phase + pitch*j, z1)
            top_next = point(upper_phase + pitch*following, z1)
            yield bottom, bottom_next, top
            yield top_next, top, bottom_next


def measure(n, m, shift=0.5, full=False):
    if not 3 <= n <= 4096 or not 1 <= m <= 4096**3:
        raise ValueError("require 3 <= n <= 4096 and 1 <= m <= 4096^3")
    if not 0 <= shift <= 1:
        raise ValueError("shift must be in [0, 1]")
    faces = 2*n*m
    if full and faces > 200_000:
        raise ValueError("full traversal limit is 200000 faces; omit --full for symmetry")
    areas = []
    projected = []
    max_edge = angle_max = 0.0
    for a, b, c in cells(n, m, shift, full):
        normal = cross(sub(b, a), sub(c, a))
        unit_scale = math.hypot(a[0]+b[0], a[1]+b[1])
        outward = ((a[0]+b[0])/unit_scale, (a[1]+b[1])/unit_scale)
        horizontal = normal[0]*outward[0] + normal[1]*outward[1]
        if horizontal <= 0:
            raise ArithmeticError("inward face orientation")
        areas.append(math.hypot(*normal)/2)
        projected.append(horizontal/2)
        angle_max = max(angle_max, math.degrees(math.atan2(abs(normal[2]), horizontal)))
        max_edge = max(max_edge, math.dist(a, b), math.dist(b, c), math.dist(c, a))
    count = 1 if full else n*m
    area = math.fsum(areas)*count
    return Measurement(n, m, shift, faces, max_edge, area, area/math.tau,
                       area/math.tau - 1, angle_max, math.fsum(projected)*count/math.tau,
                       closed_form(n, m, shift)[0])


def output(records):
    rows = iter(records)
    first = asdict(next(rows))
    writer = csv.DictWriter(sys.stdout, fieldnames=list(first), lineterminator="\n")
    writer.writeheader()
    writer.writerow(first)
    writer.writerows(asdict(row) for row in rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    mesh = commands.add_parser("mesh", help="measure one lantern as CSV")
    mesh.add_argument("n", type=int, help="vertices per ring")
    mesh.add_argument("m", type=int, help="number of axial bands")
    mesh.add_argument("--shift", type=float, default=0.5, help="phase offset in pitches (0..1)")
    mesh.add_argument("--full", action="store_true", help="visit all faces (up to 200000)")
    commands.add_parser("scan", help="emit the preregistered three-regime scan as CSV")
    args = parser.parse_args()
    try:
        if args.command == "mesh":
            output([measure(args.n, args.m, args.shift, args.full)])
        else:
            output(measure(n, n**power) for power in (1, 2, 3)
                   for n in (8, 16, 32, 64, 128, 256))
    except ValueError as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()

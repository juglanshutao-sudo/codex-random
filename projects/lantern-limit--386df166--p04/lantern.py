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


def chord(angle_mid, delta, dz=0.0):
    """End minus start, using signed angular span without subtracting close XYZ."""
    length = 2 * math.sin(delta / 2)
    return (-length * math.sin(angle_mid), length * math.cos(angle_mid), dz)


def face_vectors(n, m, shift, full):
    """Oriented base and apex edges in Cartesian space for each requested face."""
    pitch = math.tau / n
    for band in range(m if full else 1):
        phase = (band * shift % n) * pitch
        for j in range(n if full else 1):
            lower_mid = phase + (j + 0.5) * pitch
            upper_mid = lower_mid + shift * pitch
            for mid, delta, height in [(lower_mid, pitch, 1/m), (upper_mid, -pitch, -1/m)]:
                base = chord(mid, delta)
                # Subtract either endpoint; their difference is parallel to base.
                # The shorter leg retains accuracy for an almost aligned apex.
                if shift <= 0.5:
                    leg = chord(mid + (shift-1)*delta/2, shift*delta, height)
                else:
                    leg = chord(mid + shift*delta/2, (shift-1)*delta, height)
                yield cross(base, leg), (math.cos(mid), math.sin(mid))


def validate(n, m, shift, full):
    if not 3 <= n <= 4096 or not 1 <= m <= 4096**3:
        raise ValueError("require 3 <= n <= 4096 and 1 <= m <= 4096^3")
    if not 0 <= shift <= 1:
        raise ValueError("shift must be in [0, 1]")
    faces = 2*n*m
    if full and faces > 200_000:
        raise ValueError("full traversal limit is 200000 faces; omit --full for symmetry")


def measure(n, m, shift=0.5, full=False):
    validate(n, m, shift, full)
    faces = 2*n*m
    areas = []
    projected = []
    pitch = math.tau / n
    max_edge = max(2*math.sin(pitch/2),
                   math.hypot(2*math.sin(shift*pitch/2), 1/m),
                   math.hypot(2*math.sin((1-shift)*pitch/2), 1/m))
    angle_max = 0.0
    for normal, outward in face_vectors(n, m, shift, full):
        horizontal = normal[0]*outward[0] + normal[1]*outward[1]
        if horizontal <= 0:
            raise ArithmeticError("inward face orientation")
        areas.append(math.hypot(*normal)/2)
        projected.append(horizontal/2)
        angle_max = max(angle_max, math.degrees(math.atan2(abs(normal[2]), horizontal)))
    count = 1 if full else n*m
    area = math.fsum(areas)*count
    return Measurement(n, m, shift, faces, max_edge, area, area/math.tau,
                       area/math.tau - 1, angle_max, math.fsum(projected)*count/math.tau,
                       closed_form(n, m, shift)[0])


@dataclass(frozen=True)
class Tilt:
    n: int
    m: int
    shift: float
    mode: str
    schedule: str
    tilt_degrees: float
    signed_ratio: float
    formula_ratio: float
    negative_faces: int
    apex_radial_ratio: float


def tilt(n, m, shift, degrees, mode, schedule="custom", full=False):
    validate(n, m, shift, full)
    if mode not in ("coupled", "global") or not -90 <= degrees <= 90:
        raise ValueError("mode must be coupled/global and degrees must be in [-90,90]")
    delta = math.radians(degrees)
    horizontal_weight, axial_weight = math.cos(delta), math.sin(delta)
    projections = []
    apex_projections = []
    negatives = 0
    for i, (normal, radial) in enumerate(face_vectors(n, m, shift, full)):
        z = abs(normal[2]) if mode == "coupled" else normal[2]
        horizontal = normal[0]*radial[0] + normal[1]*radial[1]
        projected = (horizontal_weight*horizontal + axial_weight*z)/2
        projections.append(projected)
        negatives += projected < 0
        # Each apex radial is rotated from the base-midpoint direction.
        offset = (2*shift-1)*math.pi/n * (1 if i % 2 == 0 else -1)
        apex_x = radial[0]*math.cos(offset) - radial[1]*math.sin(offset)
        apex_y = radial[1]*math.cos(offset) + radial[0]*math.sin(offset)
        apex_projections.append((normal[0]*apex_x + normal[1]*apex_y)/2)
    geom_scale = 1 if full else n*m
    t = math.pi/n
    slope = 2*m*math.sin(shift*t)*math.sin((1-shift)*t)
    formula = math.sin(t)/t * (horizontal_weight + (slope*axial_weight if mode == "coupled" else 0))
    return Tilt(n, m, shift, mode, schedule, degrees,
                math.fsum(projections)*geom_scale/math.tau, formula,
                negatives*geom_scale, math.fsum(apex_projections)*geom_scale/math.tau)


def tilt_scan():
    for n in (8, 16, 32, 64, 128, 256):
        for m in (n, n*n, n**3):
            for shift in (0.0, 0.25, 0.5):
                for mode, name, angle in [("coupled", "exact", 0.0),
                                          ("coupled", "+1deg", 1.0),
                                          ("coupled", "-1deg", -1.0),
                                          ("coupled", "1/n_rad", math.degrees(1/n)),
                                          ("coupled", "1/n^2_rad", math.degrees(1/n**2)),
                                          ("global", "+1deg", 1.0)]:
                    yield tilt(n, m, shift, angle, mode, name)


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
    stress = commands.add_parser("tilt", help="project onto independently specified perturbed normals")
    stress.add_argument("n", type=int)
    stress.add_argument("m", type=int)
    stress.add_argument("--shift", type=float, default=0.5)
    stress.add_argument("--degrees", type=float, default=1.0, help="signed axial tilt in degrees")
    stress.add_argument("--mode", choices=("coupled", "global"), default="coupled")
    stress.add_argument("--full", action="store_true")
    commands.add_parser("tilt-scan", help="emit the phase and normal-error sensitivity experiment")
    args = parser.parse_args()
    try:
        if args.command == "mesh":
            output([measure(args.n, args.m, args.shift, args.full)])
        elif args.command == "tilt":
            output([tilt(args.n, args.m, args.shift, args.degrees, args.mode, full=args.full)])
        elif args.command == "tilt-scan":
            output(tilt_scan())
        else:
            output(measure(n, n**power) for power in (1, 2, 3)
                   for n in (8, 16, 32, 64, 128, 256))
    except ValueError as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()

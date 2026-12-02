"""Recover wind on a moving vessel or project a saved true-wind trace to the vane."""
import argparse
import csv
import math
import os
from pathlib import Path
import shutil
import sys
import tempfile


KNOTS = {"kn": 1.0, "m/s": 3600 / 1852}
SIGNS = {"starboard": 1, "port": -1}
SENSES = {"from": -1, "to": 1}
COMMON = ["sample", "source", "heading_deg", "cog_deg", "sog"]
SENSOR = ["awa_deg", "aws"]
CONFIG = ["unit", "positive", "sense", "vane_zero_deg"]
WATER = ["ctw_deg", "stw"]
TRUE = [f"{frame}_{field}" for frame in ("ground", "water")
        for field in ("east_kn", "north_kn", "from_deg", "speed_kn")]
DIAGNOSTIC = ["water_basis", "replay_awa_deg", "replay_aws", "closure_kn"]
COMPARISON = ["reported_speed_delta_kn", "reported_direction_delta_deg", "reported_vector_error_kn"]
PROJECTION = ["projection_frame", "projected_awa_deg", "projected_aws"]


def number(text, field, optional=False, speed=False):
    if optional and not text.strip():
        return None
    try:
        n = float(text)
    except ValueError:
        raise ValueError(f"{field} requires a finite number, got {text!r}") from None
    if not math.isfinite(n) or (speed and n < 0):
        raise ValueError(f"invalid {field}: {text!r}")
    return n


def read_angle(row, name, low, high):
    n = number(row.get(name, ""), name, optional=True)
    if n is not None and not low <= n <= high:
        raise ValueError(f"{name} must be in [{low}, {high}] degrees")
    return n


def demand(angle, name):
    if angle is None:
        raise ValueError(f"{name} required for nonzero speed")
    return angle


def vector(speed, bearing):
    """Components of a velocity pointing towards a true bearing."""
    radians = math.radians(bearing % 360)
    return complex(speed * math.sin(radians), speed * math.cos(radians))


def motion(speed, course, name):
    return vector(speed, demand(course, name)) if speed else 0j


def signed(degrees):
    return (degrees + 180) % 360 - 180


def bearing(velocity):
    return math.degrees(math.atan2(velocity.real, velocity.imag)) % 360


def combine(a, b):
    result = a + b
    scale = max(abs(a), abs(b))
    if not math.isfinite(abs(result)):
        raise ValueError("velocity overflow")
    # Resolve cancellation at the precision of the operands.
    if a and b and abs(result) <= 16 * math.ulp(scale):
        return 0j
    return result


def apparent(speed, angle, heading, sign, sense, zero):
    if speed == 0:
        return 0j
    direction = demand(heading, "heading_deg") + zero + sign * demand(angle, "awa_deg")
    return sense * vector(speed, direction)


def sensor(wind, boat, heading, sign, sense, zero):
    measured = combine(wind, -boat)
    if not measured:
        return None, 0.0
    angle = bearing(sense * measured) - demand(heading, "heading_deg") - zero
    return signed(sign * angle), abs(measured)


def true_fields(frame, velocity):
    if velocity is None:
        return {}
    direction = bearing(-velocity) if velocity else None
    return dict(zip((key for key in TRUE if key.startswith(frame + "_")),
                    (velocity.real, velocity.imag, direction, abs(velocity))))


def get_motion(row, frame, factor, allow_heading=False):
    if frame == "ground":
        speed = number(row["sog"], "sog", speed=True) * factor
        course = read_angle(row, "cog_deg", 0, 360)
        return motion(speed, course, "cog_deg"), "cog"
    speed = number(row.get("stw", ""), "stw", optional=True, speed=True)
    course = read_angle(row, "ctw_deg", 0, 360)
    if speed is None:
        if course is not None:
            raise ValueError("ctw_deg requires stw")
        return None, "unavailable"
    if speed == 0:
        return 0j, "stationary"
    if course is not None:
        return vector(speed * factor, course), "ctw"
    if allow_heading:
        heading = demand(read_angle(row, "heading_deg", 0, 360), "heading_deg")
        return vector(speed * factor, heading), "heading_assumed"
    return None, "ctw_missing"


def conventions(row):
    try:
        factor = KNOTS[row["unit"]]
        sign = SIGNS[row["positive"]]
        sense = SENSES[row["sense"]]
    except KeyError as err:
        raise ValueError(f"unknown unit, positive side or wind sense: {err}") from None
    zero = number(row["vane_zero_deg"], "vane_zero_deg")
    if not -180 <= zero <= 180:
        raise ValueError("vane_zero_deg must be within ±180 degrees")
    return factor, sign, sense, zero


def compare_reported(row, ground, factor):
    """Compare independent archived ground-wind channels where observed."""
    direction = read_angle(row, "reported_from_deg", 0, 360)
    speed = number(row.get("reported_speed", ""), "reported_speed", optional=True, speed=True)
    delta = {}
    if speed is not None:
        speed *= factor
        delta["reported_speed_delta_kn"] = abs(ground) - speed
    if direction is not None and ground and speed != 0:
        delta["reported_direction_delta_deg"] = signed(bearing(-ground) - direction)
    if speed == 0 or (speed is not None and direction is not None):
        reference = -motion(speed, direction, "reported_from_deg")
        delta["reported_vector_error_kn"] = abs(ground - reference)
    return delta


def recover(row, args):
    cfg = dict(zip(CONFIG, (args.unit, args.positive, args.sense, args.vane_zero_deg)))
    factor, sign, sense, zero = conventions(cfg)
    heading = read_angle(row, "heading_deg", 0, 360)
    angle = read_angle(row, "awa_deg", -360, 360)
    aws = number(row["aws"], "aws", speed=True) * factor
    wind = apparent(aws, angle, heading, sign, sense, zero)
    boat, _ = get_motion(row, "ground", factor)
    relative_to_water, basis = get_motion(row, "water", factor, args.assume_water_along_heading)
    ground = combine(wind, boat)
    water = combine(wind, relative_to_water) if relative_to_water is not None else None
    replay_angle, replay_speed = sensor(ground, boat, heading, sign, sense, zero)
    replay = apparent(replay_speed, replay_angle, heading, sign, sense, zero)
    return {**cfg, **true_fields("ground", ground), **true_fields("water", water),
            **compare_reported(row, ground, factor),
            "water_basis": basis, "replay_awa_deg": replay_angle,
            "replay_aws": replay_speed / factor, "closure_kn": abs(replay - wind)}


def project(row, args):
    frame = args.frame
    factor, sign, sense, zero = conventions(row)
    heading = read_angle(row, "heading_deg", 0, 360)
    allow_heading = row.get("water_basis") == "heading_assumed"
    boat, _ = get_motion(row, frame, factor, allow_heading)
    if boat is None:
        return {"projection_frame": frame}
    speed = number(row[f"{frame}_speed_kn"], f"{frame}_speed_kn", speed=True)
    direction = read_angle(row, f"{frame}_from_deg", 0, 360)
    true = -motion(speed, direction, f"{frame}_from_deg")
    angle, aws = sensor(true, boat, heading, sign, sense, zero)
    return {"projection_frame": frame, "projected_awa_deg": angle,
            "projected_aws": aws / factor}


def write_csv(src, out, args):
    reader = csv.reader(src, strict=True)
    header = next(reader, [])
    if not header or "" in header or len(set(header)) != len(header):
        raise ValueError("expected a CSV header with unique, nonempty names")
    if args.command == "recover":
        required = COMMON + SENSOR
        extra = CONFIG + TRUE + DIAGNOSTIC + COMPARISON
        calculate = recover
    else:
        frame = args.frame
        required = COMMON + CONFIG + [f"{frame}_from_deg", f"{frame}_speed_kn"]
        extra = PROJECTION
        calculate = project
    for key in required:
        if key not in header:
            raise ValueError(f"missing column {key}")
    if set(header).intersection(extra):
        raise ValueError("input header conflicts with generated columns")
    writer = csv.DictWriter(out, header + extra, lineterminator="\n")
    writer.writeheader()
    count = 0
    for values in reader:
        if len(values) != len(header):
            raise ValueError(f"line {reader.line_num}: expected {len(header)} columns, got {len(values)}")
        row = dict(zip(header, values))
        if not all(row[key].strip() for key in ("sample", "source")):
            raise ValueError(f"line {reader.line_num}: sample and source must identify the measurement")
        try:
            additions = calculate(row, args)
            for key, value in additions.items():
                if isinstance(value, float):
                    if not math.isfinite(value):
                        raise ValueError(f"{key} overflow")
                    additions[key] = repr(value if value else 0.0)
            writer.writerow({**row, **additions})
        except (ValueError, OverflowError) as err:
            raise ValueError(f"line {reader.line_num}, sample {row['sample']!r}: {err}") from None
        count += 1
    if not count:
        raise ValueError("no samples")


def run(args):
    path = Path(args.input)
    target = Path(args.output) if args.output else None
    if target and target.exists() and target.samefile(path):
        raise ValueError("choose an output different from the input")
    with path.open(encoding="utf-8-sig", newline="") as src:
        if target:
            with tempfile.NamedTemporaryFile("w", dir=target.parent, delete=False,
                                             encoding="utf-8", newline="") as out:
                temporary = out.name
            try:
                with open(temporary, "w", encoding="utf-8", newline="") as out:
                    write_csv(src, out, args)
                os.replace(temporary, target)
            finally:
                Path(temporary).unlink(missing_ok=True)
        else:
            with tempfile.TemporaryFile("w+", encoding="utf-8", newline="") as out:
                write_csv(src, out, args)
                out.seek(0)
                shutil.copyfileobj(out, sys.stdout)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    rec = sub.add_parser("recover", help="derive ground and available water winds from a leg")
    pro = sub.add_parser("project", help="project a saved trace to its sensor convention")
    for cmd in (rec, pro):
        cmd.add_argument("input", help="input CSV path")
        cmd.add_argument("-o", "--output", help="write CSV atomically (default: stdout)")
    rec.add_argument("--unit", choices=KNOTS, required=True, help="unit for all input speeds")
    rec.add_argument("--positive", choices=SIGNS, default="starboard", help="positive side of the vane scale")
    rec.add_argument("--sense", choices=SENSES, default="from", help="meaning of the apparent angle")
    rec.add_argument("--vane-zero-deg", default="0", help="clockwise bearing of sensor zero from bow")
    rec.add_argument("--assume-water-along-heading", action="store_true",
                     help="use heading for positive STW without CTW and mark each assumption")
    pro.add_argument("--frame", choices=("water", "ground"), default="ground")
    args = parser.parse_args()
    try:
        run(args)
    except (ValueError, csv.Error, OSError) as err:
        parser.exit(2, f"wind: {err}\n")


if __name__ == "__main__":
    main()

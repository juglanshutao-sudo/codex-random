"""Crofton Gauge: digital perimeter experiment. Python 3.10+ standard library."""
import argparse
import csv
import hashlib
import itertools
import json
import math
from pathlib import Path
import shutil
import sys
import tempfile

from core import crossings, estimates
from diagnostics import explain
from geometry import Shape, finite, raster, reference, wrap

RAW = ("shape_id", "kind", "width", "height", "pitch", "angle_deg", "phase_x", "phase_y",
       "pixels", "cross_h", "cross_v", "cross_dplus", "cross_dminus", "truth", "quad_bound",
       "method", "estimate", "signed_error", "abs_error", "relative_pct", "abs_relative_pct")
METRICS = ("n", "mean_signed_pct", "mean_abs_pct", "worst_abs_pct",
           "worst_angle_deg", "worst_phase_x", "worst_phase_y")
GROUPS = {
    "summary": ("shape_id", "pitch", "method"),
    "by_angle": ("shape_id", "pitch", "angle_deg", "method"),
    "by_phase": ("shape_id", "pitch", "phase_x", "phase_y", "method"),
}


def measure(name, shape, pitch, angle, px, py, rows):
    truth, bound = reference(shape)
    counts = crossings(rows)
    base = (name, shape.kind, shape.width, shape.height, pitch, angle, wrap(px, 1), wrap(py, 1),
            sum(row.bit_count() for row in rows), *counts, truth, bound)
    for method, estimate in estimates(counts, pitch).items():
        error = estimate - truth
        relative = error / truth * 100
        yield dict(zip(RAW, (*base, method, estimate, error, abs(error), relative, abs(relative))))


class Aggregate:
    def __init__(self):
        self.n = 0
        self.signed = self.absolute = 0.0
        self.worst = -1.0

    def add(self, record):
        self.n += 1
        self.signed += record["relative_pct"]
        absolute = record["abs_relative_pct"]
        self.absolute += absolute
        if absolute > self.worst:
            self.worst = absolute
            self.where = tuple(record[k] for k in ("angle_deg", "phase_x", "phase_y"))

    def metrics(self):
        return (self.n, self.signed/self.n, self.absolute/self.n, self.worst, *self.where)


def read_design(data):
    fields = {"shapes", "pitches", "angles_deg", "phases"}
    if not isinstance(data, dict) or set(data) != fields:
        raise ValueError(f"design keys must be {sorted(fields)}")
    for k in fields:
        if not isinstance(data[k], list) or not data[k]:
            raise ValueError(f"{k} must be a nonempty list")
    shapes = {}
    for spec in data["shapes"]:
        if not isinstance(spec, dict) or set(spec) != {"id", "kind", "width", "height"}:
            raise ValueError("each shape needs id, kind, width, height")
        name = spec["id"]
        if not isinstance(name, str) or not name.strip() or name in shapes:
            raise ValueError("shape IDs must be unique nonempty strings")
        shapes[name] = Shape(spec["kind"], spec["width"], spec["height"])
    axes = []
    for key in ("pitches", "angles_deg", "phases"):
        values = [finite(v, key, positive=key == "pitches") for v in data[key]]
        if key == "phases" and not all(0 <= v < 1 for v in values):
            raise ValueError("sweep phase coordinates must lie in [0,1)")
        if len(set(values)) != len(values):
            raise ValueError(f"{key} contains duplicate values")
        axes.append(values)
    return shapes, *axes


def sweep(config, target):
    config_bytes = config.read_bytes()
    shapes, pitches, angles, phases = read_design(json.loads(config_bytes))
    if target.exists():
        raise ValueError(f"output already exists: {target}; choose a new directory")
    target.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=".crofton-", dir=target.parent))
    stats = {group: {} for group in GROUPS}
    sample_count = 0
    try:
        (staging / "design.json").write_bytes(config_bytes)
        with (staging / "raw.csv").open("w", newline="", encoding="utf-8") as out:
            raw = csv.DictWriter(out, RAW)
            raw.writeheader()
            for name, h, angle, px, py in itertools.product(shapes, pitches, angles, phases, phases):
                shape = shapes[name]
                rows, _ = raster(shape, h, angle, px, py)
                sample_count += 1
                for record in measure(name, shape, h, angle, px, py, rows):
                    raw.writerow(record)
                    for group, fields in GROUPS.items():
                        key = tuple(record[k] for k in fields)
                        if key not in stats[group]:
                            stats[group][key] = Aggregate()
                        stats[group][key].add(record)
        for group, fields in GROUPS.items():
            with (staging / (group + ".csv")).open("w", newline="", encoding="utf-8") as out:
                writer = csv.writer(out)
                writer.writerow(fields + METRICS)
                for key, acc in stats[group].items():
                    writer.writerow((*key, *acc.metrics()))
        staging.rename(target)
    finally:
        if staging.exists():
            shutil.rmtree(staging)
    print(f"{sample_count} masks, {3*sample_count} records -> {target}")
    print("design sha256", hashlib.sha256(config_bytes).hexdigest())


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="command", required=True)
    sample = subs.add_parser("measure", help="measure one continuously defined shape")
    sample.add_argument("shape", choices=("circle", "ellipse", "rectangle"))
    sample.add_argument("--width", type=float, required=True, help="full physical width (disk diameter)")
    sample.add_argument("--height", type=float, help="full physical height; defaults to width")
    sample.add_argument("--pitch", type=float, default=1, help="physical length of one square pixel")
    sample.add_argument("--angle", type=float, default=0, help="counterclockwise degrees")
    sample.add_argument("--phase", type=float, nargs=2, default=(0, 0), metavar=("X", "Y"),
                        help="center shift in pixels, reduced modulo 1")
    sample.add_argument("--mask", action="store_true", help="print sampled mask with positive y up")
    sample.add_argument("--explain", action="store_true",
                        help="split signed error into directional and grid components")
    scan = subs.add_parser("sweep", help="run a JSON design and export four CSV files")
    scan.add_argument("design", type=Path)
    scan.add_argument("output", type=Path, help="new directory")
    args = parser.parse_args(argv)
    try:
        if args.command == "sweep":
            sweep(args.design, args.output)
            return 0
        shape = Shape(args.shape, args.width, args.width if args.height is None else args.height)
        rows, width = raster(shape, args.pitch, args.angle, *args.phase)
        if args.mask:
            if width * len(rows) > 12_000:
                raise ValueError("ASCII mask exceeds 12,000 cells; remove --mask to measure")
            for row in reversed(rows):
                print("".join("#" if row >> i & 1 else "." for i in range(width)))
        records = list(measure(shape.kind, shape, args.pitch, args.angle, *args.phase, rows))
        one = records[0]
        print(f"pixels={one['pixels']}  H,V,D+,D-={crossings(rows)}")
        print(f"truth={one['truth']:.10g}  quadrature_bound={one['quad_bound']:.3g}")
        print("method          estimate     abs error    signed %")
        for rec in records:
            print(f"{rec['method']:10}  {rec['estimate']:12.6g}  {rec['abs_error']:12.6g}  {rec['relative_pct']:+10.4f}")
        if args.explain:
            explain(records, shape, args.angle)
    except (ValueError, OSError) as exc:
        parser.exit(2, f"error: {exc}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Section Census: geometric section counts in guarded finite frames."""
import argparse
import csv
import json
import math
import random
import statistics
import sys
from bisect import bisect
from collections import defaultdict
from itertools import accumulate
from pathlib import Path
from tempfile import TemporaryDirectory


def number(value, name):
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError(f"{name} must be a finite number")
    return value


def read_protocol(path):
    c = json.loads(Path(path).read_text(encoding="utf-8"))
    required = {"box", "frame", "reference_z", "population", "diameters",
                "probabilities", "thicknesses", "gaps", "first_seed", "replicates"}
    if not isinstance(c, dict) or set(c) != required:
        raise ValueError("protocol fields must be " + ", ".join(sorted(required)))
    for key in ("population", "first_seed", "replicates"):
        if type(c[key]) != int:
            raise ValueError(f"{key} must be an integer")
    if c["first_seed"] < 0:
        raise ValueError("first_seed must be nonnegative to give distinct integer random streams")
    if c["population"] < 1 or c["replicates"] < 2:
        raise ValueError("require population >= 1 and replicates >= 2")
    for key in ("box", "frame", "reference_z"):
        if number(c[key], key) <= 0:
            raise ValueError(f"{key} must be positive")
    for key in ("diameters", "probabilities", "thicknesses", "gaps"):
        if not isinstance(c[key], list) or not c[key]:
            raise ValueError(f"{key} must be a non-empty list")
        if any(number(v, key) <= 0 for v in c[key]):
            raise ValueError(f"{key} requires positive values")
        if key != "probabilities" and len(set(c[key])) != len(c[key]):
            raise ValueError(f"duplicate {key} value")
    if len(c["diameters"]) != len(c["probabilities"]) or not math.isclose(
            sum(c["probabilities"]), 1, abs_tol=1e-12, rel_tol=0):
        raise ValueError("provide one probability per diameter, summing to 1")
    require_guard(c, max(c["diameters"]) / 2)
    return c


def require_guard(c, radius):
    margin = (c["box"] - c["frame"]) / 2
    z = c["reference_z"]
    half = max(c["thicknesses"]) / 2
    if (margin < radius or z - half < radius
            or z + max(half, max(c["gaps"])) > c["box"] - radius):
        raise ValueError("insufficient guard margin for frame, slab or lookup plane")


def generate(c, seed):
    randomizer = random.Random(seed)
    bounds = list(accumulate(c["probabilities"]))
    for _ in range(c["population"]):
        x, y, z = (randomizer.random() * c["box"] for _ in range(3))
        index = min(bisect(bounds, randomizer.random()), len(bounds) - 1)
        yield x, y, z, c["diameters"][index]


def measure(c, spheres):
    """A sphere row represents one identity through all planes and slabs."""
    side = c["frame"]
    lo = (c["box"] - side) / 2
    hi = lo + side
    z0 = c["reference_z"]
    counts = {(method, t): 0 for t in c["thicknesses"]
              for method in ("slab_center", "slab_touch")}
    counts.update({("pair_center", h): 0 for h in c["gaps"]})
    for x, y, z, diameter in spheres:
        r = diameter / 2
        center = lo <= x < hi and lo <= y < hi
        dx = max(lo - x, 0, x - hi)
        dy = max(lo - y, 0, y - hi)
        dxy2 = dx * dx + dy * dy
        if dxy2 > r * r:
            continue
        dz = abs(z - z0)
        for t in c["thicknesses"]:
            gap_z = max(0, dz - t / 2)
            if gap_z <= r:
                counts["slab_center", t] += center
                counts["slab_touch", t] += dxy2 + gap_z * gap_z <= r * r
        if center and dz <= r:
            for h in c["gaps"]:
                counts["pair_center", h] += abs(z - (z0 + h)) > r
    return counts


def read_spheres(path, c):
    seen = set()
    with Path(path).open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        fields = ["id", "x", "y", "z", "diameter"]
        if reader.fieldnames != fields:
            raise ValueError("CSV header must be id,x,y,z,diameter")
        for row in reader:
            try:
                if None in row or None in row.values():
                    raise ValueError("incorrect number of fields")
                identity = row["id"].strip()
                if not identity or identity in seen:
                    raise ValueError("id must be unique and nonempty")
                seen.add(identity)
                x, y, z, d = [number(float(row[k]), k) for k in fields[1:]]
                if min(x, y, z) < 0 or max(x, y, z) >= c["box"] or d <= 0:
                    raise ValueError("center outside box or nonpositive diameter")
                require_guard(c, d / 2)
            except (TypeError, ValueError) as err:
                raise ValueError(f"CSV line {reader.line_num}: {err}") from err
            yield x, y, z, d
        if not seen:
            raise ValueError("CSV contains no sphere records")


def csv_file(path, fields, rows):
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def expectation(c, method, width):
    mixture = list(zip(c["diameters"], c["probabilities"]))
    if method == "pair_center":
        return sum(p * min(d, width) for d, p in mixture) / width
    if method == "slab_adjusted":
        return 1.0
    if method == "slab_center":
        return 1 + sum(p * d for d, p in mixture) / width
    if method == "slab_touch":
        # Dilation of the frame prism by the sphere: faces, edge cylinders, corner ball.
        side = c["frame"]
        prism = side * side * width
        surface = 2 * side * side + 4 * side * width
        edge_coefficient = math.pi * (2 * side + width)
        total = 0.0
        for diameter, weight in mixture:
            r = diameter / 2
            volume = prism + surface * r + edge_coefficient * r**2 + 4 * math.pi * r**3 / 3
            total += weight * volume
        return total / prism
    raise ValueError(f"unknown estimator {method}")


def estimates(c, counts):
    area = c["frame"] ** 2
    mean_d = sum(d * p for d, p in zip(c["diameters"], c["probabilities"]))
    for (method, width), n in counts.items():
        yield method, width, n, n / (area * width)
        if method == "slab_center":
            yield "slab_adjusted", width, n, n / (area * (width + mean_d))


def experiment(c, output):
    truth = c["population"] / c["box"] ** 3
    grouped = defaultdict(list)
    raw = []
    for seed in range(c["first_seed"], c["first_seed"] + c["replicates"]):
        counts = measure(c, generate(c, seed))
        for method, width, n, estimate in estimates(c, counts):
            raw.append(dict(seed=seed, method=method, width=width, count=n))
            grouped[method, width].append(estimate)
    csv_file(output / "raw.csv", ["seed", "method", "width", "count"], raw)
    summary = []
    checks = []
    for (method, width), values in grouped.items():
        mean = statistics.mean(values)
        sd = statistics.stdev(values)
        se = sd / math.sqrt(len(values))
        pred = expectation(c, method, width)
        ratio = mean / truth
        summary.append(dict(method=method, width=width, replicates=len(values),
                            truth_density=truth, mean_density=mean, sd_density=sd,
                            se_density=se, mean_ratio=ratio, relative_bias=ratio - 1,
                            theory_ratio=pred))
        criterion = "post_review_touch_4se" if method == "slab_touch" else "agreement_4se"
        checks.append(dict(criterion=criterion, method=method, width=width,
                           observed=ratio, target=pred, tolerance=4 * se / truth,
                           passed=abs(ratio-pred) <= 4 * se / truth + 1e-12))
    for width in c["thicknesses"]:
        excess = sum(grouped["slab_touch", width]) - sum(grouped["slab_center", width])
        checks.append(dict(criterion="positive_edge_excess", method="slab_touch",
                           width=width, observed=excess / (truth * c["replicates"]),
                           target=0, tolerance=None, passed=excess > 0))
    for width in c["gaps"]:
        if width > max(c["diameters"]):
            ratio = statistics.mean(grouped["pair_center", width]) / truth
            checks.append(dict(criterion="wide_gap_shortfall", method="pair_center",
                               width=width, observed=ratio, target=1, tolerance=None,
                               passed=ratio < 1))
    csv_file(output / "summary.csv", list(summary[0]), summary)
    csv_file(output / "checks.csv", list(checks[0]), checks)
    return all(row["passed"] for row in checks)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    run = sub.add_parser("run", help="simulate independent seeded volumes")
    observed = sub.add_parser("measure", help="count a CSV of identified spheres")
    for child in (run, observed):
        child.add_argument("protocol", type=Path, help="sampling protocol JSON")
    observed.add_argument("spheres", type=Path, help="id,x,y,z,diameter CSV")
    run.add_argument("--out", type=Path, required=True, help="new output directory")
    args = parser.parse_args(argv)
    try:
        c = read_protocol(args.protocol)
        if args.cmd == "measure":
            counts = measure(c, read_spheres(args.spheres, c))
            writer = csv.writer(sys.stdout, lineterminator="\n")
            writer.writerow(["method", "width", "count"])
            for (method, width), count in counts.items():
                writer.writerow([method, width, count])
            return 0
        if args.out.exists():
            raise ValueError(f"output path already exists: {args.out}")
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=args.out.parent) as tmp:
            stage = Path(tmp) / "results"
            stage.mkdir()
            passed = experiment(c, stage)
            (stage / "protocol.json").write_text(json.dumps(c, indent=2) + "\n",
                                                  encoding="utf-8")
            stage.rename(args.out)
        print(f"{args.out}: {c['replicates']} volumes | checks {'PASS' if passed else 'FAIL'}")
        return 0 if passed else 1
    except (OSError, ValueError, OverflowError, csv.Error) as err:
        print(f"error: {err}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())

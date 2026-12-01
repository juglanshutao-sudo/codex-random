"""Zero-thickness Wicksell section experiment for two known sphere radii."""
import argparse
import csv
from confidence import exact_binomial, wilson
import json
import math
from pathlib import Path
import random
import sys


def geometry(a, b):
    if not (math.isfinite(a) and math.isfinite(b) and 0 < a < b):
        raise ValueError("identify two radii with 0 < small < large, both finite")
    u = a / b
    if u == 0:
        raise ValueError("radius ratio underflows binary64")
    gap = (b - a) / b
    return u, gap, math.sqrt(gap * (1 + u))


def invert(tail_probability, unit_ratio, gap, tail_given_large):
    # Equivalent to u*q / (t - (1-u)*q), with positive terms near q=1.
    c = tail_given_large
    d = ((1 - tail_probability) * c
         + tail_probability * (2 * unit_ratio * gap / (c + gap)))
    return unit_ratio * tail_probability / d, d


def estimates(k, n, a, b):
    u, gap, t = geometry(a, b)
    if not (n > 0 and 0 <= k <= n):
        raise ValueError("need at least one profile and 0 <= tail_count <= n")
    q = k / n
    w = q / t
    raw, denominator = invert(q, u, gap, t)
    size_only = u * q / ((1 - q) + u * q)
    return dict(n=n, tail_count=k, naive=q, geometry_raw=w, geometry=min(1.0, w),
                size=size_only, dual_raw=raw, dual=1.0 if q >= t else raw,
                tail_given_large=t, inverse_denominator=denominator,
                dual_outside=int(q > t))


def mapped_interval(observed_interval, a, b):
    u, gap, t = geometry(a, b)
    lower, upper = observed_interval
    upper = min(t, upper)
    p_interval = None
    if lower <= upper:
        p_interval = [0.0 if lower == 0 else invert(lower, u, gap, t)[0],
                      1.0 if upper == t else invert(upper, u, gap, t)[0]]
    return dict(status="compatible" if p_interval is not None else "empty_model_intersection",
                fraction=p_interval, observed_q_interval=observed_interval, maximum_model_q=t)


def interval(k, n, a, b):
    """V1 Wilson interval API retained for repeatable external checks."""
    return mapped_interval(wilson(k, n), a, b)["fraction"]


def inference_intervals(k, n, a, b):
    return dict(wilson95=mapped_interval(wilson(k, n), a, b),
                clopper_pearson95=mapped_interval(exact_binomial(k, n), a, b))


def draw(a, b, p, n, seed, path, floor=0.0):
    """Generate fixed n observed profiles. Each row retains candidate index for audit."""
    u, _, _ = geometry(a, b)
    if n < 1 or not 0 <= p <= 1 or not 0 <= floor < a:
        raise ValueError("require n >= 1, 0 <= fraction <= 1 and 0 <= floor < small")
    hit = u * (1-p) + p
    w = p / hit
    rng = random.Random(seed)
    rows = []
    i = 0
    # Zero-thickness plane; both paths reject the same optional detection floor.
    while len(rows) < n:
        i += 1
        if i > max(1_000_000, 1000 * n):
            raise ValueError("draw budget exhausted; use conditional sampling or a lower detection floor")
        if path == "centers":
            r = b if rng.random() < p else a
            height = rng.random() * b
            if height >= r:
                continue
            profile = r * math.sqrt(((r-height)/r) * (1+height/r))
        elif path == "conditional":
            r = b if rng.random() < w else a
            v = rng.random()
            profile = r * math.sqrt(1-v*v)
        else:
            raise ValueError("unknown generator")
        if profile >= floor:
            rows.append((i, r, profile))
    return rows, i


def summarize(rows, attempts, a, b):
    n = len(rows)
    return dict(attempts=attempts, large_hits=sum(r == b for _, r, _ in rows),
                **estimates(sum(x > a for _, _, x in rows), n, a, b))


def read_profiles(path, a, b):
    geometry(a, b)
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f, strict=True)
        if (reader.fieldnames or []).count("profile_radius") != 1:
            raise ValueError("CSV requires exactly one profile_radius column")
        k = n = 0
        for row in reader:
            try:
                x = float(row["profile_radius"])
                if not (0 <= x <= b) or None in row:
                    raise ValueError()
            except (TypeError, ValueError):
                raise ValueError(f"invalid profile_radius or extra field at row {reader.line_num}") from None
            n += 1
            k += x > a
    point = estimates(k, n, a, b)
    intervals = inference_intervals(k, n, a, b)
    return dict(**point, dual_wilson95=intervals["wilson95"]["fraction"], intervals=intervals)


def write_rows(path, rows, columns):
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(columns)
        w.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sim = sub.add_parser("simulate", help="draw n accepted profiles with a seeded generator")
    infer = sub.add_parser("infer", help="infer number fraction from a profile_radius column")
    for cmd in [sim, infer]:
        cmd.add_argument("--small", type=float, required=True)
        cmd.add_argument("--large", type=float, required=True)
    sim.add_argument("--fraction", type=float, required=True, help="true 3D number fraction")
    sim.add_argument("--n", type=int, required=True, help="accepted profile count")
    sim.add_argument("--seed", type=int, required=True)
    sim.add_argument("--path", choices=["centers", "conditional"], default="centers")
    sim.add_argument("--floor", type=float, default=0, help="drop profiles below this radius")
    sim.add_argument("--out", type=Path, required=True)
    infer.add_argument("csv", type=Path)
    study = sub.add_parser("study", help="reproduce both 3,200-repetition study arms and stress cases")
    study.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == "simulate":
            rows, attempts = draw(args.small, args.large, args.fraction, args.n, args.seed, args.path, args.floor)
            write_rows(args.out, rows, ("candidate", "sphere_radius", "profile_radius"))
            result = summarize(rows, attempts, args.small, args.large)
        elif args.command == "infer":
            result = read_profiles(args.csv, args.small, args.large)
        else:
            from study import run
            result = run(args.out)
        print(json.dumps(result, ensure_ascii=False, allow_nan=False, indent=2))
    except (ValueError, OSError, csv.Error) as error:
        parser.exit(2, f"error: {error}\n")


if __name__ == "__main__":
    main()

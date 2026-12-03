"""Compare three Gutenberg–Richter b estimates on an aligned magnitude catalog."""
import argparse
import csv
import json
import math
import sys
from collections import Counter
from decimal import Decimal, InvalidOperation
from fractions import Fraction
from pathlib import Path

from inference import estimates, interval, small_exact_limits, LOG10


def decimal_value(value):
    try:
        number = Decimal(value)
        if number.is_finite():
            return Fraction(number)
    except (InvalidOperation, TypeError, ValueError):
        pass
    raise ValueError(f"expected a finite decimal, got {value!r}")


def read_bins(stream, width, first):
    reader = csv.DictReader(stream, strict=True)
    fields = reader.fieldnames or []
    candidates = [name for name in ('magnitude', 'mag') if name in fields]
    if len(candidates) != 1 or len(set(fields)) != len(fields):
        raise ValueError("CSV needs exactly one magnitude or mag column and unique headers")
    hist = Counter()
    for row in reader:
        try:
            if None in row or None in row.values():
                raise ValueError("row length differs from header")
            value = decimal_value(row[candidates[0]])
            step = (value - first) / width
            if step.denominator != 1:
                raise ValueError(f"{row[candidates[0]]} lies off the declared grid")
            count = int(row['count']) if 'count' in fields else 1
            if count < 0:
                raise ValueError("count must be a nonnegative integer")
            hist[int(step)] += count
        except ValueError as exc:
            raise ValueError(f"line {reader.line_num}: {exc}") from exc
    return hist


def number(x):
    return x if math.isfinite(x) else "unbounded"


def analyze(hist, width, first, cuts):
    total = sum(hist.values())
    rows = []
    for cut in cuts:
        kept = [(k - cut, v) for k, v in hist.items() if k >= cut and v]
        n = sum(v for _, v in kept)
        steps = sum(k * v for k, v in kept)
        row = dict(cut_bins=cut, first_center=float(first + cut * width),
                   n=n, excluded=total-n, sum_steps=steps)
        if n:
            geo, naive, half = estimates(n, steps, float(width))
            low, high = interval(n, steps, float(width))
            row.update(status="all_at_cut" if steps == 0 else "ok", geometric=number(geo),
                       naive=number(naive), half_bin=half, lr95=[number(low), number(high)])
        else:
            row.update(status="empty", geometric=None, naive=None, half_bin=None, lr95=None)
        row["exact95"] = ([number(x/(float(width)*LOG10)) for x in small_exact_limits(n, steps)]
                          if 1 <= n <= 64 else None)
        rows.append(row)
    return dict(total=total, bin_width=float(width), results=rows)


def display(x):
    if x is None:
        return "—"
    if isinstance(x, str):
        return "∞"
    return f"{x:.4f}"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("catalog", type=Path, help="CSV with magnitude or mag and optional count")
    parser.add_argument("--width", required=True, help="positive bin spacing")
    parser.add_argument("--first-center", required=True, help="first reporting-bin center")
    parser.add_argument("--cut", nargs="+", type=int, default=[0], help="skip these numbers of bins, e.g. 0 1 2")
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    args = parser.parse_args(argv)
    try:
        width, first = map(decimal_value, (args.width, args.first_center))
        if width <= 0 or not math.isfinite(float(width)) or float(width) == 0:
            raise ValueError("width must be finite and positive at working precision")
        if any(k < 0 for k in args.cut):
            raise ValueError("cuts must be nonnegative integers")
        with args.catalog.open(encoding="utf-8-sig", newline="") as stream:
            hist = read_bins(stream, width, first)
        report = analyze(hist, width, first, args.cut)
        if args.json:
            print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
        else:
            print(f"{report['total']} catalog events  |  bin width {report['bin_width']:g}")
            print("First center   Events  Geometric   Naive    Half-bin   95% geometric LR interval")
            for r in report["results"]:
                limits = ", ".join(map(display, r["lr95"])) if r["lr95"] else "empty selection"
                print(f"{r['first_center']:12g} {r['n']:8d} {display(r['geometric']):>9} "
                      f"{display(r['naive']):>8} {display(r['half_bin']):>11}   [{limits}]")
                if r["exact95"]:
                    print(" " * 14 + "Small-catalog exact 95% interval: [" +
                          ", ".join(map(display, r["exact95"])) + "]")
    except (OSError, UnicodeError, ValueError, csv.Error, OverflowError) as exc:
        print(f"catalog error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Audit scores for one laboratory round. One result per laboratory and unit."""
import argparse
import csv
import math
import sys
from statistics import fmean, median

METHODS = ("mean_in", "mean_out", "median_in", "median_out", "external")


def read_round(path):
    with open(path, encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source, strict=True)
        if reader.fieldnames != ["lab", "value"]:
            raise ValueError("expected CSV header lab,value")
        labs, values, seen = [], [], set()
        for row in reader:
            label = (row["lab"] or "").strip()
            if not label or label in seen or None in row or row["value"] is None:
                raise ValueError(f"line {reader.line_num}: require a unique lab and one value")
            try:
                value = float(row["value"])
            except ValueError:
                raise ValueError(f"line {reader.line_num}: invalid value") from None
            if not math.isfinite(value):
                raise ValueError(f"line {reader.line_num}: require a finite value")
            labs.append(label)
            values.append(value)
            seen.add(label)
    if len(values) < 2:
        raise ValueError("at least two distinct laboratories are required")
    return labs, values


def score(labs, values, scale, threshold, reference):
    for name, param in (("scale", scale), ("threshold", threshold)):
        if not math.isfinite(param) or param <= 0:
            raise ValueError(f"{name} must be finite and positive")
    if reference is not None and not math.isfinite(reference):
        raise ValueError("reference must be finite")
    full_mean, full_median = fmean(values), median(values)
    for index, (lab, value) in enumerate(zip(labs, values)):
        peers = values[:index] + values[index + 1:]
        centers = (full_mean, fmean(peers), full_median, median(peers), reference)
        for method, center in zip(METHODS, centers):
            if center is None:
                continue
            z = (value - center) / scale
            if not math.isfinite(z):
                raise ValueError("value or score exceeds the numeric range; rescale units")
            yield lab, value, method, center, scale, z, threshold, int(abs(z) >= threshold)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", help="UTF-8 CSV, header lab,value")
    parser.add_argument("--scale", required=True, type=float, help="preset assessment standard deviation")
    parser.add_argument("--threshold", type=float, default=2.0, help="two-sided inclusive warning cutoff")
    parser.add_argument("--reference", type=float, help="independent target in input units")
    args = parser.parse_args()
    try:
        labs, values = read_round(args.input)
        records = list(score(labs, values, args.scale, args.threshold, args.reference))
    except (ValueError, OverflowError, OSError, csv.Error) as exc:
        parser.exit(2, f"input error: {exc}\n")
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["lab", "value", "method", "center", "scale", "score", "threshold", "flag"])
    writer.writerows(records)


if __name__ == "__main__":
    main()

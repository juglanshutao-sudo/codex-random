#!/usr/bin/env python3
"""Audit one laboratory round using the exact decimal values in the CSV."""
import argparse
import csv
import sys
from decimal import Decimal, InvalidOperation, localcontext
from fractions import Fraction
from statistics import median

METHODS = ("mean_in", "mean_out", "median_in", "median_out", "external")


def decimal_input(token):
    """Preserve every supplied decimal digit for cutoff decisions."""
    if isinstance(token, Fraction):
        return token
    try:
        value = Decimal(str(token))
    except (InvalidOperation, ValueError):
        raise ValueError("expected a finite decimal number") from None
    if not value.is_finite():
        raise ValueError("expected a finite decimal number")
    if abs(value.as_tuple().exponent) > 1000 or len(value.as_tuple().digits) > 1000:
        raise ValueError("decimal exponent and precision must fit within 1000")
    return Fraction(value)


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
                value = decimal_input(row["value"])
            except ValueError as exc:
                raise ValueError(f"line {reader.line_num}: {exc}") from None
            labs.append(label)
            values.append(value)
            seen.add(label)
    if len(values) < 2:
        raise ValueError("at least two distinct laboratories are required")
    return labs, values


def score(labs, values, scale, threshold, reference):
    scale, threshold = decimal_input(scale), decimal_input(threshold)
    if scale <= 0 or threshold <= 0:
        raise ValueError("scale and threshold must be positive")
    reference = None if reference is None else decimal_input(reference)
    values = [decimal_input(v) for v in values]
    total, n = sum(values), len(values)
    full_mean, full_median = total/n, median(values)
    for index, (lab, value) in enumerate(zip(labs, values)):
        peers = values[:index] + values[index + 1:]
        centers = (full_mean, (total-value)/(n-1), full_median, median(peers), reference)
        for method, center in zip(METHODS, centers):
            if center is None:
                continue
            z = (value - center) / scale
            yield lab, value, method, center, scale, z, threshold, int(abs(z) >= threshold)


def printable(number):
    with localcontext() as context:
        context.prec = 34
        return str(Decimal(number.numerator) / Decimal(number.denominator))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", help="UTF-8 CSV, header lab,value")
    parser.add_argument("--scale", required=True, help="preset assessment standard deviation")
    parser.add_argument("--threshold", default="2", help="two-sided inclusive warning cutoff")
    parser.add_argument("--reference", help="independent target in input units")
    args = parser.parse_args()
    try:
        labs, values = read_round(args.input)
        records = list(score(labs, values, args.scale, args.threshold, args.reference))
    except (ValueError, OSError, csv.Error) as exc:
        parser.exit(2, f"input error: {exc}\n")
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["lab", "value", "method", "center", "scale", "score", "threshold", "flag", "score_fraction"])
    for lab, value, method, center, scale, z, threshold, flag in records:
        writer.writerow([lab, printable(value), method, printable(center), printable(scale),
                         printable(z), printable(threshold), flag, str(z)])


if __name__ == "__main__":
    main()

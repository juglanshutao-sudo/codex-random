"""Audit oscillator gate averages, preserving their physical timestamps."""
import argparse
import csv
import math
import sys

import numpy as np

from allan import estimates


def read_ticks(stream):
    rows = csv.DictReader(stream)
    if rows.fieldnames != ["tick", "frequency"]:
        raise ValueError("expected CSV header tick,frequency")
    values = []
    first = None
    for line, row in enumerate(rows, start=2):
        if None in row or row["frequency"] is None:
            raise ValueError(f"line {line}: expected two fields")
        try:
            tick = int(row["tick"])
            cell = row["frequency"].strip()
            value = float(cell) if cell else np.nan
        except (TypeError, ValueError):
            raise ValueError(f"line {line}: invalid tick or frequency") from None
        if cell and not math.isfinite(value):
            raise ValueError(f"line {line}: use a blank frequency for missing data")
        if first is None:
            first = tick
        index = tick-first
        if index < len(values) or index >= 1_000_000:
            raise ValueError(f"line {line}: ticks must increase and span at most 1,000,000 gates")
        values.extend([np.nan]*(index-len(values)))
        values.append(value)
    if not values:
        raise ValueError("CSV has no observations")
    return np.asarray(values)


def audit_rows(y, m, cadence):
    fits = estimates(y, m)
    observed = np.flatnonzero(np.isfinite(y))
    genuine = fits["contiguous"][1]
    rows = []
    for method, (value, used) in fits.items():
        elapsed = ""
        if used:
            span = 2*m
            if method == "compress":
                # Each frequency reading spans one gate, including the last one.
                span = int(np.max(observed[2*m-1:] - observed[:len(observed)-2*m+1] + 1))
            elapsed = span*cadence
        rows.append({"tau_s": m*cadence, "method": method, "oadev": value if used else "",
                     "method_pairs": used, "genuine_pairs": genuine,
                     "bridged_or_held_pairs": used-genuine, "max_pair_elapsed_s": elapsed})
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=argparse.FileType("r", encoding="utf8"))
    parser.add_argument("--cadence", type=float, default=1., help="physical seconds per tick")
    parser.add_argument("--factors", type=int, nargs="+", default=(1, 2, 4, 8, 16, 32, 64, 128))
    args = parser.parse_args()
    if not math.isfinite(args.cadence) or args.cadence <= 0 or min(args.factors) <= 0:
        parser.error("cadence and averaging factors must be positive and finite")
    try:
        with args.csv as stream:
            y = read_ticks(stream)
    except (ValueError, csv.Error) as exc:
        parser.error(str(exc))
    rows = [row for m in args.factors for row in audit_rows(y, m, args.cadence)]
    writer = csv.DictWriter(sys.stdout, fieldnames=rows[0].keys(), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)


if __name__ == "__main__":
    main()

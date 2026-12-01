#!/usr/bin/env python3
"""Measure the cost of suppressing Fourier ringing around a periodic pulse."""
import argparse
import csv
from fractions import Fraction
import json
from pathlib import Path

from diagnostics import continuum_metrics
from gibbs import METHODS, analyze, compare_with_resolution, independent_peak, smooth_controls


DUTIES = (0.5, 1 / 3, 1 / 32)
BUDGETS = (7, 15, 31, 63)
GRIDS = (8192, 16384)


def write_table(path, rows):
    with path.open("w", newline="", encoding="utf-8") as output:
        writer = csv.DictWriter(output, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def experiment(path):
    path.mkdir(parents=True, exist_ok=True)
    rows, controls, witnesses = [], [], []
    broad_pass = True
    for points in GRIDS:
        for budget in BUDGETS:
            for method in METHODS:
                controls.append(smooth_controls(budget, points, method))
            for duty in DUTIES:
                hard, soft = [analyze(duty, budget, points, method) for method in METHODS]
                rows.extend((hard, soft))
                if duty >= 1 / 3 and budget >= 15:
                    broad_pass &= (hard["excursion"] > .06 and hard["width"] is not None
                                   and soft["width"] is not None and soft["width"] > hard["width"])
                if duty == .5:
                    expected = independent_peak(budget)
                    witnesses.append(dict(points=points, budget=budget, measured=hard["maximum"],
                                          integral=expected, deviation=abs(hard["maximum"] - expected)))
    write_table(path / "pulses.csv", rows)
    write_table(path / "controls.csv", controls)
    write_table(path / "witness.csv", witnesses)
    coarse = [row for row in rows if row["points"] == GRIDS[0]]
    fine = [row for row in rows if row["points"] == GRIDS[1]]
    sensitivity = []
    for a, b in zip(coarse, fine):
        resolved_a, resolved_b = a["width"] is not None, b["width"] is not None
        sensitivity.append(dict(duty=a["duty"], budget=a["budget"], method=a["method"],
                                excursion_delta=b["excursion"] - a["excursion"],
                                width_delta=b["width"] - a["width"] if resolved_a and resolved_b else None,
                                resolution_agrees=resolved_a == resolved_b))
    write_table(path / "sensitivity.csv", sensitivity)
    verdict = {
        "H1": all(r["excursion"] <= 1e-10 for r in rows if r["method"] == "fejer"),
        "H2": broad_pass,
        "H3": all(abs(r["sine_error"] - r["sine_prediction"]) <= 1e-12 and
                  r["dc_error"] <= 1e-12 for r in controls),
        "independent_peak": all(w["deviation"] <= 1e-9 for w in witnesses),
    }
    (path / "verdict.json").write_text(json.dumps(verdict, indent=2) + "\n")
    return verdict


def parse_duty(text):
    try:
        return Fraction(text)
    except (ValueError, ZeroDivisionError) as error:
        raise argparse.ArgumentTypeError("expected a finite fraction such as 1/3") from error


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    compare = sub.add_parser("compare", help="measure both methods on one pulse")
    compare.add_argument("--duty", type=parse_duty, default=Fraction(1, 2), help="0 < duty < 1, e.g. 1/3")
    compare.add_argument("--budget", type=int, default=31, help="highest harmonic (1–2047)")
    compare.add_argument("--points", type=int, default=8192, help="even grid size, at least 2K+2")
    exp = sub.add_parser("experiment", help="reproduce the frozen corpus as CSV and JSON")
    exp.add_argument("directory", type=Path)
    args = parser.parse_args()
    if args.command == "experiment":
        verdict = experiment(args.directory)
        print(json.dumps(verdict, indent=2))
        return 0 if all(verdict.values()) else 1
    if not 0 < args.duty < 1 or not 1 <= args.budget <= 2047:
        parser.error("duty must be in (0,1) and budget in [1,2047]")
    if args.points % 2 or not 2 * args.budget + 2 <= args.points <= 1_048_576:
        parser.error("points must be even, at least 2K+2, and at most 1048576")
    duty = float(args.duty)
    if not 0 < duty < 1:
        parser.error("duty is too close to 0 or 1 to represent")
    rows = []
    for method in METHODS:
        row = compare_with_resolution(duty, args.budget, args.points, method)
        row["continuous"] = continuum_metrics(row)
        rows.append(row)
    print(json.dumps(rows, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

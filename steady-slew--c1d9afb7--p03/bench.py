"""Reproduce the saturation recovery experiment with the Python standard library."""
import argparse
import csv
import json
from pathlib import Path
from statistics import median

from model import STRATEGIES, Sample, design, score, simulate


def cell_rows(case):
    scores = {strategy: score(case, simulate(case, strategy)) for strategy in STRATEGIES}
    for strategy, metrics in scores.items():
        yield dict(case_id=case.id, group="long" if case.hold >= 420 else "short",
                   gain_c_per_pct=case.gain, tau_s=case.tau, delay_s=case.delay,
                   hold_s=case.hold, noise_seed=case.seed, strategy=strategy, **metrics,
                   gain_vs_plain=1 - metrics["iae_c_s"] / scores["plain"]["iae_c_s"])


def outcomes(rows):
    summary = {}
    for group in ("long", "short"):
        table = [r for r in rows if r["group"] == group and r["strategy"] == "tracking"]
        worst = min(table, key=lambda r: r["gain_vs_plain"])
        wins = sum(r["gain_vs_plain"] >= 0.20 for r in table)
        summary[group] = dict(paired_cells=len(table), at_least_20pct=wins,
                              higher_iae_than_plain=sum(r["gain_vs_plain"] < 0 for r in table),
                              median_fractional_reduction=median(r["gain_vs_plain"] for r in table),
                              worst_case=worst["case_id"], worst_fractional_reduction=worst["gain_vs_plain"])
    summary["h1_supported"] = 10 * summary["long"]["at_least_20pct"] >= 9 * summary["long"]["paired_cells"]
    return summary


def save_rows(path, rows):
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def save_trace(path, case):
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(("case_id", "strategy", *Sample._fields))
        for strategy in STRATEGIES:
            for sample in simulate(case, strategy):
                writer.writerow((case.id, strategy, *sample))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    sweep = commands.add_parser("sweep", help="run all 384 controller trials")
    sweep.add_argument("directory", type=Path, help="destination for cells.csv and summary.json")
    trace = commands.add_parser("trace", help="export all three 1 Hz trajectories for one case")
    trace.add_argument("case_id")
    trace.add_argument("csv", type=Path)
    demo = commands.add_parser("demo", help="compare the three methods on one case")
    demo.add_argument("case_id", nargs="?", default="h420-g92-t175-d16-clean")
    commands.add_parser("cases", help="list all 128 valid case IDs")
    args = parser.parse_args()
    cases = {case.id: case for case in design()}
    if args.action == "cases":
        print("\n".join(cases))
        return
    if args.action == "sweep":
        rows = [row for case in cases.values() for row in cell_rows(case)]
        report = json.dumps(outcomes(rows), indent=2, allow_nan=False) + "\n"
        args.directory.mkdir(parents=True, exist_ok=True)
        save_rows(args.directory / "cells.csv", rows)
        (args.directory / "summary.json").write_text(report, encoding="utf-8")
        print(report, end="")
        return
    if args.case_id not in cases:
        parser.error("Unknown case ID. Run 'python3 bench.py cases' to list the design.")
    case = cases[args.case_id]
    if args.action == "trace":
        args.csv.parent.mkdir(parents=True, exist_ok=True)
        save_trace(args.csv, case)
        return
    print(f"{case.id} | 80 to 45 °C after {case.hold} s | 600 s recovery")
    print("controller     IAE (°C·s)  gain vs PI   release (s)  settling (s)")
    for r in cell_rows(case):
        settled = r["settled_s"] if r["settled_s"] is not None else "censored"
        release = r["release_s"] if r["release_s"] is not None else "censored"
        print(f'{r["strategy"]:13s} {r["iae_c_s"]:10.2f} {r["gain_vs_plain"]:11.1%}'
              f' {str(release):>13} {str(settled):>13}')


if __name__ == "__main__":
    main()

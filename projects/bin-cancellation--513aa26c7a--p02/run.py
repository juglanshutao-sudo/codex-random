#!/usr/bin/env python3
"""CLI for generating and reopening an exact calibration certificate bundle."""
import argparse
import csv
import json
import os
import tempfile
from pathlib import Path

from calibration import certificate, choose_edges, load_table, quantile_balance, simulate_null, write_csv
from plate import svg_plate


def export(args):
    rows = load_table(args.input)
    edges = choose_edges(rows, width=args.width, edges=args.edges, quantiles=args.quantiles,
                         quantile_rule=args.quantile_rule)
    strata, bins, scores = certificate(rows, edges)
    balance = quantile_balance(rows, bins, args.quantiles) if args.quantiles is not None else None
    dest = args.out
    if dest.exists():
        raise ValueError(f"output path already exists: {dest}")
    if args.reps < 0:
        raise ValueError("reps must be nonnegative")
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".calibration-", dir=dest.parent) as staging:
        stage = Path(staging) / "report"
        stage.mkdir()
        write_csv(stage/"strata.csv", strata)
        write_csv(stage/"bins.csv", bins)
        data = dict(schema=1, edges=[str(v) for v in edges], scores=scores,
                    binning=dict(width=args.width, edges=args.edges, quantiles=args.quantiles),
                    null_reps=args.reps, seed=args.seed)
        if balance is not None:
            data["binning"]["quantile_rule"] = args.quantile_rule or "crossing"
            data["quantile_balance"] = balance
        if args.reps:
            series = []
            def capture():
                for draw in simulate_null(rows, edges, args.reps, args.seed):
                    series.append((draw["fine"], draw["coarse"], draw["cancelled"]))
                    yield draw
            write_csv(stage/"null-draws.csv", capture())
            metrics = {}
            for key, values in zip(("fine", "coarse", "cancelled"), zip(*series)):
                ordered = sorted(values)
                def at_percent(percent):
                    # Inverse empirical CDF, including ties, without interpolation.
                    return ordered[(len(ordered)*percent+99)//100-1]
                metrics[key] = dict(mean=sum(ordered)/len(ordered), p05=at_percent(5), p95=at_percent(95))
            data["calibrated_null"] = metrics
        (stage/"summary.json").write_text(json.dumps(data, indent=2, default=str)+"\n", encoding="utf8")
        (stage/"reliability.svg").write_text(svg_plate(strata, bins, scores)+"\n", encoding="utf8")
        os.rename(stage, dest)
    return scores, balance, [b["n"] for b in bins]


def main():
    parser = argparse.ArgumentParser(description="Measure within-bin cancellation of calibration error.")
    parser.add_argument("input", type=Path, help="CSV with p,n,events columns")
    parser.add_argument("--out", required=True, type=Path, help="new report directory")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--width", help="equal width, default 0.1; the last bin can be shorter")
    group.add_argument("--edges", help="strictly increasing comma-separated edges, including 0,1")
    group.add_argument("--quantiles", type=int, help="requested frequency-weighted bins; preserve tied forecasts")
    parser.add_argument("--quantile-rule", choices=("crossing", "nearest"),
                        help="with --quantiles: first crossed rank (default) or nearest feasible rank")
    parser.add_argument("--seed", type=int, default=20261202)
    parser.add_argument("--reps", type=int, default=0, help="conditional calibrated-null replicates")
    args = parser.parse_args()
    try:
        scores, balance, counts = export(args)
    except (OSError, ValueError, ZeroDivisionError, csv.Error) as error:
        parser.exit(2, f"error: {error}\n")
    print(f"n={scores['n']} fine={scores['fine']} binned={scores['coarse']} cancelled={scores['cancelled']} brier={scores['brier']}")
    if balance is not None:
        shown = ",".join(map(str, counts[:12]))
        if len(counts) > 12:
            shown += ",... (all counts in bins.csv)"
        print(f"quantiles={balance['occupied_bins']}/{balance['requested_bins']} occupied "
              f"target={balance['target_count']} max_abs_gap={balance['max_abs_count_gap']} counts={shown}")


if __name__ == "__main__":
    main()

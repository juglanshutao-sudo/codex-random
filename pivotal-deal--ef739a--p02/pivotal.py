#!/usr/bin/env python3
"""Inspect a custom vote or run the locked comparison from docs/protocol.md."""
import argparse
import csv
import sys
from math import sqrt
from pathlib import Path
from statistics import mean, stdev

from power import BUDGETS, GAMES, METHODS, QuotaProfile, check_budget, exact, loss, sample


def stream(name, budget, method, repeat):
    return f"pivotal-deal/v1/{name}/{budget}/{method}/{repeat}"


def compare(weights, quota, budget, repeat):
    truth = exact(weights, quota)
    iid, paired = truth.risks(budget)
    counts = [sample(weights, quota, m, budget,
                     stream(f"{weights}/{quota}", budget, m, repeat)) for m in METHODS]
    print(f"weights={weights}  quota={quota}  evaluations/method={budget}  seed={repeat}")
    print("voter  weight   power   both_pivotal   covariance   iid_count   reverse_count")
    for j, (w, p, d, cov) in enumerate(zip(weights, truth.power, truth.both, truth.covariance())):
        print(f"{j+1:5} {w:7} {str(p):>7} {str(d):>14} {str(cov):>12} {counts[0][j]:11} {counts[1][j]:15}")
    print(f"exact expected squared loss: iid={iid}  reverse={paired}")
    print("reverse/iid risk ratio:", paired / iid if iid else "undefined (both zero)")


def sweep(weights, budget):
    check_budget(budget)
    profile = QuotaProfile(weights)
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["quota_min", "quota_max", "iid_risk", "reverse_risk", "ratio", "effect"])
    for q in range(1, profile.total + 1):
        upper = q * profile.scale
        iid, paired = profile.at(upper).risks(budget)
        if iid == 0:
            effect = "zero-risk"
        elif paired == iid:
            effect = "equal"
        else:
            effect = "helps" if paired < iid else "hurts"
        writer.writerow([upper - profile.scale + 1, upper, iid, paired,
                         paired / iid if iid else "", effect])


def study(directory):
    directory.mkdir(parents=True, exist_ok=True)
    with (directory / "runs.csv").open("w", newline="") as runs, (directory / "summary.csv").open("w", newline="") as summary:
        rows, table = csv.writer(runs), csv.writer(summary)
        rows.writerow(["game", "budget", "method", "repeat", "counts", "squared_loss"])
        table.writerow(["game", "budget", "iid_observed", "reverse_observed",
                        "iid_exact", "reverse_exact", "ratio_observed", "ratio_exact",
                        "delta_observed", "delta_exact", "delta_mcse", "delta_z"])
        for name, (weights, quota) in GAMES.items():
            truth = exact(weights, quota)
            for budget in BUDGETS:
                losses = {m: [] for m in METHODS}
                for repeat in range(256):
                    for method in METHODS:
                        counts = sample(weights, quota, method, budget, stream(name, budget, method, repeat))
                        error = loss(counts, truth)
                        rows.writerow([name, budget, method, repeat, " ".join(map(str, counts)), error])
                        losses[method].append(error)
                iid, reverse = (mean(losses[m]) for m in METHODS)
                differences = [r - i for r, i in zip(losses["reverse"], losses["iid"])]
                delta = mean(differences)
                mcse = stdev(differences) / sqrt(len(differences))
                base, paired = truth.risks(budget)
                exact_delta = paired - base
                table.writerow([name, budget, iid, reverse, base, paired,
                                reverse / iid if iid else "", paired / base if base else "",
                                delta, exact_delta, mcse, (delta - float(exact_delta)) / mcse if mcse else ""])
    print(f"9216 estimates in {directory / 'runs.csv'}; 18 comparisons in {directory / 'summary.csv'}")


def weights_arg(value):
    try:
        return tuple(int(x) for x in value.split(","))
    except ValueError as error:
        raise argparse.ArgumentTypeError("use comma-separated integer weights") from error


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    one = commands.add_parser("compare", help="inspect estimates, power and exact vector risks")
    one.add_argument("--weights", required=True, type=weights_arg)
    one.add_argument("--quota", required=True, type=int)
    one.add_argument("--budget", type=int, default=128)
    one.add_argument("--seed", type=int, default=0)
    curve = commands.add_parser("sweep", help="write exact risk for every quota as CSV")
    curve.add_argument("--weights", required=True, type=weights_arg)
    curve.add_argument("--budget", type=int, default=128)
    many = commands.add_parser("study", help="rerun the preregistered six-game study")
    many.add_argument("--out", required=True, type=Path, help="directory for runs.csv and summary.csv")
    args = parser.parse_args()
    try:
        if args.command == "compare":
            compare(args.weights, args.quota, args.budget, args.seed)
        elif args.command == "sweep":
            sweep(args.weights, args.budget)
        else:
            study(args.out)
    except (ValueError, OSError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Sensitivity of two static checkpoints to an uncertain forecast of burst location."""
import argparse
import csv
from functools import cache
from itertools import combinations
from statistics import mean
import sys

from engine import execute, periodic, static_actions
from planner import plan

LENGTHS = (24, 48, 64)
POLICIES = ("periodic", "blind", "trust", "calibrated")
FIELDS = ("n", "slots", "forecast", "assumed_quarters", "policy", "cut_a", "cut_b",
          "valid_starts", "replay_if_correct", "sum_replay_if_wrong", "expected_numerator",
          "expected_denominator", "minimum", "maximum")


def population(n):
    width = n // 8
    return [[20 if start <= i < start + width else 1 for i in range(n)]
            for start in range(n - width + 1)]


def expected_numerators(totals, forecast_weights, quarter, count):
    # Weight on the correct onset is quarter/4. All other onsets share the balance.
    return [quarter * (count - 1) * forecast + (4 - quarter) * (total - forecast)
            for total, forecast in zip(totals, forecast_weights)]


def coefficients(n, cuts):
    """Count how often each edge is traversed after the initial forward pass."""
    counts = [0] * n
    for start, stop in zip((0, *cuts), (*cuts, n)):
        for i in range(start, stop):
            counts[i] = stop - i - 1
    return counts


def decisions(n):
    cases = population(n)
    count = len(cases)
    totals = list(map(sum, zip(*cases)))
    blind = plan(totals, 2, "static").cuts
    fixed = periodic(n, 2)

    @cache
    def outcomes(cuts):
        counts = coefficients(n, cuts)
        return [sum(a * b for a, b in zip(weights, counts)) for weights in cases]

    for forecast, weights in enumerate(cases):
        trust = plan(weights, 2, "static").cuts
        for quarter in range(5):
            predicted = expected_numerators(totals, weights, quarter, count)
            calibrated = plan(predicted, 2, "static").cuts
            for policy, cuts in zip(POLICIES, (fixed, blind, trust, calibrated)):
                replays = outcomes(cuts)
                same = replays[forecast]
                different = sum(replays) - same
                numerator = quarter * (count - 1) * same + (4 - quarter) * different
                yield dict(zip(FIELDS, (n, 2, forecast, quarter, policy, *cuts, count, same,
                                        different, numerator, 4 * (count - 1),
                                        min(replays), max(replays))))


def show_summary(path):
    with open(path, newline="", encoding="utf-8") as stream:
        rows = [{k: (v if k == "policy" else int(v)) for k, v in row.items()}
                for row in csv.DictReader(stream)]
    index = {(r["n"], r["forecast"], r["assumed_quarters"], r["policy"]): r for r in rows}
    keys = {(n, f, q, p) for n in LENGTHS for f in range(n - n // 8 + 1)
            for q in range(5) for p in POLICIES}
    if set(index) != keys or len(rows) != len(keys):
        raise ValueError("incomplete or duplicate scenario rows")

    def expected(n, assumed, actual, policy):
        selected = [r for (length, _, q, p), r in index.items()
                    if (length, q, p) == (n, assumed, policy)]
        return mean((actual * (r["valid_starts"] - 1) * r["replay_if_correct"]
                     + (4 - actual) * r["sum_replay_if_wrong"]) / r["expected_denominator"]
                    for r in selected)

    print(f"Rows: {len(rows)} | slots: 2 | conditional expected replay averaged over forecast onsets")
    print("   n  reliability    periodic       blind       trust  calibrated")
    for n in LENGTHS:
        for q in range(5):
            values = [expected(n, q, q, p) for p in POLICIES]
            print(f"{n:4} {q/4:12.2f}" + "".join(f"{v:12.2f}" for v in values))
    print("n=48 calibrated: assumed reliability by row, true reliability by column")
    print("assumed/true       0.00        0.25        0.50        0.75        1.00")
    for assumed in range(5):
        print(f"{assumed/4:12.2f}" + "".join(f"{expected(48, assumed, real, 'calibrated'):12.2f}"
                                                for real in range(5)))


def brute_profiles(n, cases):
    # Enumerate each feasible pair, then reach each target from the nearest stored state.
    result = {}
    for a, b in combinations(range(1, n), 2):
        values = []
        for weights in cases:
            total = 0
            for target in range(n):
                base = b if target >= b else a if target >= a else 0
                total += sum(weights[base:target])
            values.append(total)
        result[(a, b)] = values
    return result


def verify():
    all_pairs = brute_profiles(24, population(24))
    finite = executed = 0
    for n in LENGTHS:
        cases = population(n)
        seen = set()
        for row in decisions(n):
            if row["policy"] != "calibrated":
                continue
            cuts = (row["cut_a"], row["cut_b"])
            # Verify stored decision costs through the operational interpreter on every chosen
            # layout and every actual burst, independently of the coefficient expression.
            if cuts not in seen:
                seen.add(cuts)
                counts = coefficients(n, cuts)
                for weights in cases:
                    actual = execute(weights, 2, static_actions(n, cuts)).replay
                    assert actual == sum(a * b for a, b in zip(weights, counts))
                    executed += 1
            if n == 24:
                q = row["assumed_quarters"]
                forecast = row["forecast"]
                count = len(cases)
                mixture = [q * (count - 1) if z == forecast else 4 - q for z in range(count)]
                optimum = min(sum(x * y for x, y in zip(mixture, v)) for v in all_pairs.values())
                assert optimum == row["expected_numerator"]
                finite += 1
    print(f"Exhaustive 24-step two-cut optimal expected numerators: {finite} of {finite}")
    print(f"Operational replay checks over distinct selected calibrated layouts and onsets: {executed}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("trials", help="write all forecast decisions as CSV to stdout")
    sub.add_parser("verify", help="run operational and exhaustive decision checks")
    stats = sub.add_parser("summary", help="summarize a trials CSV file")
    stats.add_argument("csv")
    args = parser.parse_args()
    if args.command == "trials":
        writer = csv.DictWriter(sys.stdout, FIELDS, lineterminator="\n")
        writer.writeheader()
        for n in LENGTHS:
            writer.writerows(decisions(n))
    elif args.command == "summary":
        show_summary(args.csv)
    else:
        verify()


if __name__ == "__main__":
    main()

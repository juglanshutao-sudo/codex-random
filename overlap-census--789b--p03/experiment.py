#!/usr/bin/env python3
"""Run registered designs or supply a two-visit, two-stratum sampling design."""
import argparse
import csv
from fractions import Fraction as F
from pathlib import Path
from random import Random
from census import Design, allocations, rows_and_summary
from designs import DESIGNS


def probability_pair(text):
    try:
        rates = tuple(F(item) for item in text.split(","))
    except (ValueError, ZeroDivisionError) as error:
        raise argparse.ArgumentTypeError("use two finite probabilities, such as 9/10,1/2") from error
    if len(rates) != 2 or any(rate < 0 or rate > 1 for rate in rates):
        raise argparse.ArgumentTypeError("enter probabilities for A,B in [0,1]")
    return rates


def draw(d, size, strata_weights, rng):
    pick = rng.randrange(sum(strata_weights.values()))
    for k, weight in strata_weights.items():
        if pick < weight:
            a = rng.sample(range(d.group_a), k)
            b = rng.sample(range(d.group_a, d.population), size-k)
            return sorted(a+b)
        pick -= weight
    raise ArithmeticError("sampling weights exhausted")


def repeats(name, d, count, seed):
    rng = Random(f"overlap-census/{seed}/{name}")
    first = allocations(d.population, d.group_a, d.first, d.p1)
    second = allocations(d.population, d.group_a, d.second, d.p2)
    for i in range(1, count+1):
        a = draw(d, d.first, first, rng)
        b = draw(d, d.second, second, rng)
        yield dict(case=name, seed=seed, trial=i, first_ids=" ".join(map(str, a)),
                   second_ids=" ".join(map(str, b)), overlap=len(set(a).intersection(b)))


def write_table(path, rows, *, fields=None):
    with path.open("x", newline="", encoding="utf-8") as target:
        out = csv.DictWriter(target, fieldnames=fields or rows[0].keys(), lineterminator="\n")
        out.writeheader()
        out.writerows(rows)


def pretty(x):
    if x is None:
        return "—"
    value = float(x)
    if 0 < abs(value) < 0.0001:
        return f"{value:.2e}"
    return f"{value:.4f}"


def run(designs, out, count, seed):
    for d in designs.values():
        d.validate()
    out.mkdir(exist_ok=True, parents=True)
    targets = ["pmf.csv", "summary.csv", "repeats.csv"]
    if any((out / name).exists() for name in targets):
        raise ValueError("output already contains experiment data; choose a new directory")
    series, summaries, trials = [], [], []
    print("case         E[R]   P(zero)  LP bias | R>0   Chapman bias | all   95% cover")
    for name, d in designs.items():
        rows, m = rows_and_summary(d)
        series.extend(dict(case=name, **row) for row in rows)
        summaries.append(dict(case=name, **m))
        trials.extend(repeats(name, d, count, seed))
        print(f"{name:11} {pretty(m['E_R']):>7}  {pretty(m['p_zero']):>7}  "
              f"{pretty(m['lp_bias_given_positive']):>13}  {pretty(m['chap_bias_all']):>18}  {pretty(m['coverage95']):>10}")
    write_table(out / targets[0], series)
    write_table(out / targets[1], summaries)
    write_table(out / targets[2], trials, fields=["case","seed","trial","first_ids","second_ids","overlap"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="mode", required=True)
    suite = sub.add_parser("suite", help="reproduce all nine registered designs")
    case = sub.add_parser("case", help="run one custom fixed-size design")
    for cmd in (suite, case):
        cmd.add_argument("--out", type=Path, required=True, help="directory for new CSV files")
        cmd.add_argument("--repeats", type=int, default=64)
        cmd.add_argument("--seed", type=int, default=78903)
    case.add_argument("--population", type=int, required=True)
    case.add_argument("--group-a", type=int, required=True)
    case.add_argument("--first", type=int, required=True)
    case.add_argument("--second", type=int, required=True)
    case.add_argument("--p1", type=probability_pair, required=True, metavar="A,B")
    case.add_argument("--p2", type=probability_pair, required=True, metavar="A,B")
    args = parser.parse_args()
    if not 0 <= args.repeats <= 10000:
        parser.error("repeats must be in 0..10000")
    if args.mode == "case":
        designs = {"custom": Design(args.population, args.group_a, args.first, args.second, args.p1, args.p2)}
    else:
        designs = DESIGNS
    try:
        run(designs, args.out, args.repeats, args.seed)
    except (ValueError, OSError) as error:
        parser.exit(2, f"experiment: {error}\n")


if __name__ == "__main__":
    main()

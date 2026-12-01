#!/usr/bin/env python3
"""Print or reproduce a first-collision survival study."""
import argparse
import csv
import math
from fractions import Fraction
from pathlib import Path
import sys

from urn import Urn, simulate

CASES = {
    "uniform365": [1] * 365,
    "uniform32": [1] * 32,
    "ramp365": list(range(1, 366)),
    "hotspot365": [156] + [1] * 364,
    "twins441": [4, 4, 1],
    "twins522": [5, 2, 2],
    "singleton": [1],
}
SEEDS = (19, 73, 211)
TRIALS, DRAWS, THRESHOLD = 5000, 60, 0.02
RAW_FIELDS = ("case", "seed", "trials", "n", "first_repeats", "still_distinct",
              "exact_survival", "poisson_survival", "signed_error", "mc_survival")


def rows(name, urn, draws, trials, seed, fractions=False):
    exact = urn.exact(draws)
    histogram = simulate(urn, draws, trials, seed)
    alive = trials
    for n, probability in enumerate(exact):
        alive -= histogram[n]
        estimate = urn.poisson(n)
        row = dict(zip(("case", "seed", "trials", "n"), (name, seed, trials, n)))
        row.update(first_repeats=histogram[n], still_distinct=alive,
                   exact_survival=float(probability), poisson_survival=estimate,
                   signed_error=estimate - float(probability), mc_survival=alive / trials)
        if fractions:
            row["exact_fraction"] = str(probability)
        yield row


def dump(stream, fields, records):
    writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
    writer.writeheader()
    writer.writerows(records)


def sweep(out):
    out.mkdir(parents=True, exist_ok=True)
    bound = math.sqrt(math.log(2 * len(CASES) * len(SEEDS) / 0.05) / (2 * TRIALS))
    summaries = []
    all_rows = []
    for name, weights in CASES.items():
        urn = Urn(weights)
        sim_sup = 0.
        for seed in SEEDS:
            run = list(rows(name, urn, DRAWS, TRIALS, seed))
            sim_sup = max(sim_sup, max(abs(r["mc_survival"] - r["exact_survival"]) for r in run))
            all_rows.extend(run)
        worst = max(run, key=lambda r: abs(r["signed_error"]))
        first = next((r["n"] for r in run if abs(r["signed_error"]) > THRESHOLD), "")
        median = next((r["n"] for r in run if r["exact_survival"] <= 0.5), "")
        summaries.append(dict(case=name, support=len(urn.weights), pair_probability=str(urn.pair),
                              median_repeat=median, first_error_over_002=first, worst_n=worst["n"],
                              signed_error_at_worst=worst["signed_error"], max_mc_error=sim_sup,
                              simultaneous_dkw_bound=bound))
    for filename, fields, records in (("curves.csv", RAW_FIELDS, all_rows),
                                      ("summary.csv", summaries[0].keys(), summaries)):
        with (out / filename).open("w", newline="", encoding="utf-8") as f:
            dump(f, fields, records)
    return len(all_rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    single = commands.add_parser("case", help="write one empirical and analytical curve as CSV")
    weights = single.add_mutually_exclusive_group(required=True)
    weights.add_argument("--weights", help="comma-separated rational weights, e.g. 0.5,1/4,1/4")
    weights.add_argument("--preset", choices=CASES)
    single.add_argument("--draws", type=int, default=DRAWS, help="last draw included")
    single.add_argument("--trials", type=int, default=TRIALS)
    single.add_argument("--seed", type=int, default=SEEDS[0])
    single.add_argument("--fractions", action="store_true", help="include exact rational survival")
    moments = commands.add_parser("moments", help="explain the third-draw survival by inclusion-exclusion")
    moments.add_argument("--weights", required=True, help="comma-separated rational weights")
    study = commands.add_parser("sweep", help="reproduce the frozen seven-case experiment")
    study.add_argument("--out", type=Path, required=True)
    opt = parser.parse_args()
    if opt.command == "moments":
        try:
            urn = Urn(opt.weights.split(","))
        except ValueError as exc:
            parser.error(str(exc))
        triple = Fraction(sum(w**3 for w in urn.weights), urn.total**3)
        print(f"q2 = {urn.pair}")
        print(f"q3 = {triple}")
        print(f"survival at draw 3 = {1 - 3 * urn.pair + 2 * triple}")
        return
    if opt.command == "sweep":
        count = sweep(opt.out)
        print(f"{count} draw-level records in {opt.out}")
        return
    try:
        urn = Urn(CASES[opt.preset] if opt.preset else opt.weights.split(","))
        if opt.draws < 0 or opt.trials < 1:
            raise ValueError("draws must be nonnegative and trials must be positive")
        fields = RAW_FIELDS + (("exact_fraction",) if opt.fractions else ())
        dump(sys.stdout, fields, rows(opt.preset or "custom", urn, opt.draws,
                                     opt.trials, opt.seed, opt.fractions))
    except ValueError as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()

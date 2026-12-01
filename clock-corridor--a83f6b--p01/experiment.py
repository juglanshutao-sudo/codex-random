"""Reproduce Clock Corridor or estimate the offset from a four-stamp CSV."""
import argparse
import csv
import json
import math
import random
from dataclasses import asdict
from pathlib import Path
from statistics import mean, median

from clock_model import estimate, exchange

REGIMES = {"S": (2000, 2000, 4000, 4000),
           "Q": (2000, 2000, 8000, 2000),
           "F": (8000, 2000, 4000, 4000)}
BUDGETS = (1, 8, 32, 128)
METHODS = ("intersection", "minimum_rtt", "median_midpoint")


def simulate(regime, seed):
    """Share uniform draws across regimes. Trial seeds are independent replicates."""
    rng = random.Random(seed)
    truth = rng.randint(-50000, 50000)
    floor_f, floor_r, mean_f, mean_r = REGIMES[regime]
    stamps = []
    for i in range(max(BUDGETS)):
        f = floor_f + round(rng.expovariate(1 / mean_f))
        r = floor_r + round(rng.expovariate(1 / mean_r))
        stamps.append(exchange(i * 1000000, truth, f, r, 137))
    return truth, stamps


def observe(regime, seed):
    truth, stamps = simulate(regime, seed)
    rows = []
    for n in BUDGETS:
        result = estimate(stamps[:n])
        row = dict(regime=regime, seed=seed, probes=n, truth=truth,
                   lower=result.lower, upper=result.upper, width=result.upper-result.lower)
        for method in METHODS:
            row[method] = float(getattr(result, method))
        rows.append(row)
    return rows


def nearest_rank(values, probability):
    ordered = sorted(values)
    return ordered[math.ceil(probability * len(ordered)) - 1]


def paired_ratio(rows):
    errors = [(abs(r["intersection"]-r["truth"]), abs(r["minimum_rtt"]-r["truth"]))
              for r in rows]

    def ratio(pairs):
        first, second = zip(*pairs)
        return nearest_rank(first, 0.95) / nearest_rank(second, 0.95)

    rng = random.Random(7801)
    samples = [ratio(rng.choices(errors, k=len(errors))) for _ in range(2000)]
    upper = nearest_rank(samples, 0.975)
    return dict(ratio=ratio(errors), lower95=nearest_rank(samples, 0.025), upper95=upper,
                paired_trials=len(rows), bootstrap_seed=7801, resamples=2000,
                gate=0.80, supported=upper < 0.80)


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def read_trace(path):
    with path.open(newline="", encoding="utf-8-sig") as f:
        reader = csv.reader(f, strict=True)
        if next(reader, None) != ["t1", "t2", "t3", "t4"]:
            raise ValueError("expected header t1,t2,t3,t4 (integer microseconds)")
        rows = []
        for row in reader:
            try:
                if len(row) != 4:
                    raise ValueError
                rows.append(tuple(map(int, row)))
            except ValueError:
                raise ValueError(f"line {reader.line_num}: expected four integers") from None
    return rows


def run(out):
    raw = []
    failures = dict(coverage=0, widened=0, singleton_disagreement=0, below_floor_sum=0)
    for regime in REGIMES:
        for seed in range(1000, 1256):
            trial = observe(regime, seed)
            failures["widened"] += sum(b["width"] > a["width"] for a, b in zip(trial, trial[1:]))
            failures["singleton_disagreement"] += len({trial[0][m] for m in METHODS}) != 1
            for row in trial:
                failures["coverage"] += not row["lower"] <= row["truth"] <= row["upper"]
                failures["below_floor_sum"] += row["width"] < sum(REGIMES[regime][:2])
            raw.extend(trial)
    summary = []
    for regime in REGIMES:
        for n in BUDGETS:
            cell = [r for r in raw if r["regime"] == regime and r["probes"] == n]
            for method in METHODS:
                signed = [r[method]-r["truth"] for r in cell]
                absolute = list(map(abs, signed))
                summary.append(dict(regime=regime, probes=n, method=method, trials=len(cell),
                                    median_abs_us=median(absolute), p95_abs_us=nearest_rank(absolute, 0.95),
                                    bias_us=mean(signed), interval_coverage=mean(
                                        r["lower"] <= r["truth"] <= r["upper"] for r in cell),
                                    median_interval_width_us=median(r["width"] for r in cell)))
    primary = paired_ratio([r for r in raw if r["regime"] == "Q" and r["probes"] == 32])
    report = dict(raw_rows=len(raw), scenarios=len(REGIMES)*len(BUDGETS), failures=failures, primary=primary)
    out.mkdir(parents=True, exist_ok=True)
    write_csv(out/"trials.csv", raw)
    write_csv(out/"summary.csv", summary)
    (out/"decision.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    if any(failures.values()):
        raise ValueError(f"acceptance invariant failed: {failures}")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("run", help="replay all preregistered conditions").add_argument("directory", type=Path)
    sub.add_parser("inspect", help="calculate exact offset bounds in microseconds").add_argument("csv", type=Path)
    compare = sub.add_parser("compare", help="compare the first probe and full trace against known truth")
    compare.add_argument("csv", type=Path)
    compare.add_argument("--truth-us", type=int, required=True)
    args = parser.parse_args()
    try:
        if args.command == "run":
            result = run(args.directory)
        elif args.command == "compare":
            rows = read_trace(args.csv)
            result = []
            for n in sorted({1, len(rows)}):
                point = estimate(rows[:n])
                result.append(dict(probes=n, truth_us=args.truth_us,
                                   interval=[point.lower, point.upper],
                                   width_us=point.upper-point.lower,
                                   covered=point.lower <= args.truth_us <= point.upper,
                                   estimate_us={m: str(getattr(point, m)) for m in METHODS},
                                   absolute_error_us={m: str(abs(getattr(point, m)-args.truth_us))
                                                      for m in METHODS}))
        else:
            # Exact rational strings also preserve fractional offsets at large clock origins.
            result = {k: str(v) for k,v in asdict(estimate(read_trace(args.csv))).items()}
        print(json.dumps(result, indent=2))
    except (ValueError, OSError, csv.Error) as exc:
        parser.exit(2, f"clock-corridor: {exc}\n")


if __name__ == "__main__":
    main()

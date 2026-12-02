"""Reproduce the prespecified censoring study using Python's standard library."""
import argparse
import csv
import math
import random
from collections import defaultdict
from pathlib import Path
from statistics import fmean, stdev

from identification import bounds
from population import population_curve
from naive import baselines
from survival import risk_table, integrate


REGIMES = ("full", "day12", "independent", "fragile_early", "durable_early")
HORIZONS = (4, 8, 12)
SIZES = (60, 360)
METHODS = ("km", "complete_case", "censor_as_event")


def cohort(n, seed):
    rng = random.Random(seed)
    records = []
    for _ in range(n):
        fragile = rng.random() < 0.5
        probability = 0.35 if fragile else 0.06
        lifetime = 1 + math.floor(math.log1p(-rng.random()) / math.log1p(-probability))
        records.append((lifetime, fragile, rng.random()))
    return records


def observe(records, regime):
    sample = []
    for lifetime, fragile, draw in records:
        if regime == "full":
            end = lifetime
        elif regime == "day12":
            end = 12
        else:
            short_probability = {"independent": 0.5, "fragile_early": 0.8 if fragile else 0.2,
                                 "durable_early": 0.2 if fragile else 0.8}[regime]
            end = 3 if draw < short_probability else 12
        sample.append((min(lifetime, end), int(lifetime <= end)))
    return sample


def truth(horizon):
    return fmean((1 - (1 - p) ** horizon) / p for p in (0.35, 0.06))


def trials():
    for n in SIZES:
        for seed in range(64):
            records = cohort(n, seed)
            for regime in REGIMES:
                sample = observe(records, regime)
                table = risk_table(sample)
                mixed_ties = sum(step["failures"] > 0 and step["censored"] > 0 for step in table)
                censored = sum(1 - event for _, event in sample)
                for horizon in HORIZONS:
                    yield dict(n=n, seed=seed, regime=regime, horizon=horizon,
                               truth=truth(horizon),
                               full_data=fmean(min(t, horizon) for t, _, _ in records),
                               censored=censored, mixed_tie_days=mixed_ties,
                               risk_at_horizon=sum(t >= horizon for t, _ in sample),
                               km=integrate(table, horizon), **baselines(sample, horizon))


def summary(raw):
    groups = defaultdict(list)
    for row in raw:
        groups[(row["n"], row["regime"], row["horizon"])].append(row)
    for (n, regime, horizon), rows in groups.items():
        for method in METHODS:
            valid = [row for row in rows if row[method] is not None]
            errors = [row[method] - row["truth"] for row in valid]
            paired = [row[method] - row["full_data"] for row in valid]
            yield dict(n=n, regime=regime, horizon=horizon, method=method, seeds=len(rows),
                       defined=len(valid), censor_fraction=fmean(row["censored"]/n for row in rows),
                       bias=fmean(errors) if errors else None,
                       mcse=stdev(errors)/math.sqrt(len(errors)) if len(errors)>1 else None,
                       rmse=math.sqrt(fmean(e*e for e in errors)) if errors else None,
                       versus_full=fmean(paired) if paired else None)


def paired_shifts(raw):
    """Pair by sample size, horizon and seed before calculating sampling variation."""
    independent = {(r["n"], r["horizon"], r["seed"]): r["km"]
                   for r in raw if r["regime"] == "independent"}
    groups = defaultdict(list)
    for row in raw:
        if row["regime"] in ("fragile_early", "durable_early"):
            baseline = independent[row["n"], row["horizon"], row["seed"]]
            diffs = groups[row["n"], row["horizon"], row["regime"]]
            if baseline is not None and row["km"] is not None:
                diffs.append(row["km"] - baseline)
    for (n, horizon, regime), diffs in groups.items():
        yield dict(n=n, horizon=horizon, regime=regime, defined_pairs=len(diffs),
                   shift=fmean(diffs) if diffs else None,
                   paired_mcse=stdev(diffs)/math.sqrt(len(diffs)) if len(diffs)>1 else None)


def identification_trials():
    """Check exact endpoint attainability and location of the complete-data oracle."""
    for n in SIZES:
        for seed in range(64):
            records = cohort(n, seed)
            for regime in REGIMES:
                sample = observe(records, regime)
                for horizon in HORIZONS:
                    endpoints = bounds(sample, horizon)
                    total = sum(min(t, horizon) for t, _, _ in records)
                    if not endpoints["lower_total_days"] <= total <= endpoints["upper_total_days"]:
                        raise AssertionError("complete-data cohort outside observational bounds")
                    yield dict(n=n, seed=seed, regime=regime, horizon=horizon,
                               full_data_total_days=total, **endpoints)


def write_rows(path, rows):
    rows = iter(rows)
    first = next(rows)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=first.keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerow(first)
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("evidence"))
    dest = parser.parse_args().out
    dest.mkdir(exist_ok=True, parents=True)
    rows = list(trials())
    write_rows(dest / "trials.csv", rows)
    write_rows(dest / "summary.csv", summary(rows))
    write_rows(dest / "identification.csv", identification_trials())
    write_rows(dest / "paired.csv", paired_shifts(rows))
    write_rows(dest / "population.csv", (r for name in REGIMES for r in population_curve(name)))


if __name__ == "__main__":
    main()

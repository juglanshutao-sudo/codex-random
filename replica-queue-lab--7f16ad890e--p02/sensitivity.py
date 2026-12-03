"""Exploratory finite-window and matched-dependence studies for the two-server race."""

import argparse
from array import array
from bisect import bisect_right
import math
from pathlib import Path
from random import Random
from statistics import fmean, stdev

from experiment import SEEDS, T_CRITICAL_11DF, csv_write
from model import Job, jobs, percentile95, replay, theory


def interval(values):
    if len(values) != len(SEEDS):
        raise ValueError("paired t interval requires 12 independent seeds")
    mean = fmean(values)
    width = T_CRITICAL_11DF * stdev(values) / math.sqrt(len(values))
    return mean, mean - width, mean + width


def cold_start_difference(arrivals, service, ends, start, size):
    """Replay the same suffix from an empty queue; stop at the first common departure."""
    cold_free = 0.0
    difference = 0.0
    for i in range(start, start + size):
        cold_free = max(cold_free, arrivals[i]) + service[i]
        if cold_free == ends[i]:
            break
        difference += cold_free - ends[i]
    return difference / size


def warmup_study(out):
    # Windows overlap deliberately. They are alternative views of the same trace.
    windows = [(0, 20000), (2000, 20000), (10000, 20000), (50000, 20000),
               (50000, 100000), (50000, 1000000)]
    blocks = [(50000 + 20000 * i, 20000) for i in range(5)]
    window_runs, block_runs, summaries = [], [], []
    for rho, corr in ((0.65, 0.5), (0.49, 1.0)):
        exact = theory(rho, corr)["race_mean_theory"]
        for seed in SEEDS:
            arrivals, service, ends, response = (array("d") for _ in range(4))
            for row in replay(jobs(rho, corr, 1050000, seed)):
                arrivals.append(row["arrival"])
                service.append(row["unused_replica_work"])
                ends.append(row["race_end"])
                response.append(row["race_end"] - row["arrival"])
            for schedule, destination in ((windows, window_runs), (blocks, block_runs)):
                for offset, count in schedule:
                    difference = cold_start_difference(arrivals, service, ends, offset, count)
                    destination.append(dict(rho=rho, corr=corr, seed=seed, warmup=offset,
                                            measured=count, race_mean=fmean(response[offset:offset+count]),
                                            cold_minus_warm=difference))
        for kind, schedule, raw in (("window", windows, window_runs), ("block", blocks, block_runs)):
            for offset, count in schedule:
                selected = [r for r in raw if r["rho"] == rho
                            and r["warmup"] == offset and r["measured"] == count]
                values = [r["race_mean"] for r in selected]
                mean, lo, hi = interval(values)
                cold, cold_lo, cold_hi = interval([r["cold_minus_warm"] for r in selected])
                # Precision/accuracy criterion, evaluated per window. No independence
                # assumption across overlapping windows or consecutive time blocks.
                summaries.append(dict(kind=kind, rho=rho, corr=corr, warmup=offset, measured=count,
                                      seeds=len(values), mean=mean, lo95=lo, hi95=hi, exact=exact,
                                      relative_error=(mean - exact) / exact,
                                      cold_minus_warm=cold, cold_lo95=cold_lo, cold_hi95=cold_hi,
                                      within_10pct_band=lo >= .9 * exact and hi <= 1.1 * exact))
    csv_write(out / "windows-by-seed.csv", window_runs)
    csv_write(out / "blocks-by-seed.csv", block_runs)
    csv_write(out / "diagnostics.csv", summaries)


# Identical and antithetic Exp(1) pairs have covariance 1 and 1 - pi^2/6.
IDENTICAL_PROB = 1 - 6 / math.pi ** 2
LOG_TWO = math.log(2)
MIX_M1 = 1 - (1 - IDENTICAL_PROB) * LOG_TWO
MIX_M2 = 2 - (1 - IDENTICAL_PROB) * (2 * LOG_TWO + LOG_TWO ** 2)
MODELS = {"independent": (0.5, 0.5), "matched_mixture": (MIX_M1, MIX_M2)}


def open_uniform(rng):
    u = rng.random()
    while u == 0:
        u = rng.random()
    return u


def comparison_jobs(rho, seed, count, family):
    rng = Random(seed)
    arrival = 0.
    for _ in range(count):
        arrival += rng.expovariate(2 * rho)
        u, v, selector = open_uniform(rng), open_uniform(rng), rng.random()
        primary = -math.log(u)
        if family == "independent":
            secondary = -math.log(v)
        elif family == "matched_mixture":
            secondary = primary if selector < IDENTICAL_PROB else -math.log1p(-u)
        else:
            raise ValueError("unknown dependence family")
        yield Job(arrival, primary, secondary)


def dependence_run(rho, family, seed, warmup=10000, measured=60000):
    m1, m2 = MODELS[family]
    load = 2 * rho * m1
    x, b, base_t, race_t, service = [], [], [], [], []
    race_departures = []
    for idx, row in enumerate(replay(comparison_jobs(rho, seed, warmup + measured, family)), 1):
        race_departures.append(row["race_end"])
        if idx in (warmup + measured // 2, warmup + measured):
            # Double-send always completes in arrival order.
            outstanding = idx - bisect_right(race_departures, row["arrival"])
            if idx == warmup + measured // 2:
                outstanding_mid = outstanding
        if idx <= warmup:
            continue
        x.append(row["primary"])
        b.append(row["secondary"])
        base_t.append(row["base_end"] - row["arrival"])
        if load < 1:
            race_t.append(row["race_end"] - row["arrival"])
        service.append(row["unused_replica_work"])

    x_mean, b_mean = fmean(x), fmean(b)
    x_var = fmean((v - x_mean) ** 2 for v in x)
    b_var = fmean((v - b_mean) ** 2 for v in b)
    cov = fmean((a - x_mean) * (v - b_mean) for a, v in zip(x, b))
    race_mean = fmean(race_t) if load < 1 else None
    return dict(rho=rho, family=family, seed=seed, warmup=warmup, measured=measured,
                primary_mean=x_mean, secondary_mean=b_mean, primary_variance=x_var,
                secondary_variance=b_var, primary_p95=percentile95(x),
                secondary_p95=percentile95(b), pearson=cov/math.sqrt(x_var*b_var),
                mean_min=fmean(service), mean_min_squared=fmean(v*v for v in service),
                race_work=2*fmean(service), race_load_theory=load,
                base_mean=fmean(base_t), race_mean=race_mean,
                race_p95=percentile95(race_t) if load < 1 else None,
                delta_mean=race_mean-fmean(base_t) if load < 1 else None,
                race_mean_theory=m1 + rho*m2/(1-load) if load < 1 else None,
                race_outstanding_mid=outstanding_mid, race_outstanding_end=outstanding)


def dependence_study(out):
    runs, summaries, differences = [], [], []
    for rho in (.65, .9):
        cells = {}
        for name in MODELS:
            cell = [dependence_run(rho, name, seed) for seed in SEEDS]
            cells[name] = cell
            runs.extend(cell)
            result = dict(rho=rho, family=name, seeds=len(cell))
            for key in cell[0]:
                if key in {"rho", "family", "seed", "warmup", "measured"}:
                    continue
                values = [row[key] for row in cell]
                result[key] = fmean(values) if values[0] is not None else None
            summaries.append(result)
        for metric in ("race_work", "race_mean", "race_p95", "race_outstanding_end"):
            values = [(a[metric], b[metric]) for a, b in zip(cells["independent"], cells["matched_mixture"])]
            mean, lo, hi = (interval([b - a for a, b in values])
                            if values[0][1] is not None else (None, None, None))
            differences.append(dict(rho=rho, metric=metric, mix_minus_independent=mean,
                                    lo95=lo, hi95=hi))
    csv_write(out / "dependence-by-seed.csv", runs)
    csv_write(out / "dependence-summary.csv", summaries)
    csv_write(out / "dependence-paired.csv", differences)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("study", choices=("warmup", "dependence"))
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    if args.study == "warmup":
        warmup_study(args.out)
    else:
        dependence_study(args.out)

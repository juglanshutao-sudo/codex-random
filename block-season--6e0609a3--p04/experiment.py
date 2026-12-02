"""Reproducible finite-sample coverage experiment. Run from the project directory."""
import argparse
import csv
from gzip import GzipFile
from io import TextIOWrapper
import json
from math import sqrt
from pathlib import Path
import platform
from statistics import NormalDist

import numpy as np

from block_season import bootstrap, oracle_se, stationary_series

METHODS = [("iid", 1)] + [(m, k) for m in ("fixed", "moving") for k in (2, 4, 8, 16, 32)]
METHOD_ID = {"iid": 1, "fixed": 2, "moving": 3}
Z = NormalDist().inv_cdf(.975)
RHO = [-.6, 0., .7, .95]
RAW_FIELDS = ["n", "rho", "trial", "method", "length", "mean", "lower", "upper", "conditional_se"]


def wilson(successes, trials):
    p = successes / trials
    den = 1 + Z**2 / trials
    mid = (p + Z**2 / (2 * trials)) / den
    rad = Z * sqrt(p * (1 - p) / trials + Z**2 / (4 * trials**2)) / den
    return mid - rad, mid + rad


def series_for(seed, n, rho, trial):
    return stationary_series(n, rho, np.random.default_rng([seed, n, RHO.index(rho), trial, 0]))


def resample_rng(seed, n, rho, trial, method, length):
    return np.random.default_rng([seed, n, RHO.index(rho), trial, METHOD_ID[method], length])


def write_csv(path, records):
    with path.open("w", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=list(records[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)


def describe(n, rho, method, length, endpoints, means, ses, truth):
    lower, upper = endpoints.T
    hit = (lower <= 0) & (0 <= upper)
    left, right = wilson(hit.sum(), len(hit))
    return dict(n=n, rho=rho, method=method, length=length, trials=len(hit),
                covered=int(hit.sum()), coverage=float(hit.mean()), wilson_low=left, wilson_high=right,
                width=float(np.mean(upper-lower)), mean_se=float(np.mean(ses)), oracle_se=truth,
                empirical_se=float(np.std(means, ddof=1)), width_ratio=float(np.mean(upper-lower)/(2*Z*truth)))


def paired(n, rho, name, method_hit, baseline_hit):
    delta = method_hit.astype(float) - baseline_hit.astype(float)
    d = float(delta.mean())
    se = float(delta.std(ddof=1) / sqrt(len(delta)))
    return dict(n=n, rho=rho, contrast=name, trials=len(delta), gain=int((delta>0).sum()),
                loss=int((delta<0).sum()), difference=d, mc_se=se, ci_low=d-Z*se, ci_high=d+Z*se)


def study_cell(n, rho, trials, draws, seed, writer):
    methods = METHODS + [("oracle", 0)]
    means = np.empty(trials)
    endpoints = np.empty((len(methods), trials, 2))
    ses = np.empty((len(methods), trials))
    oracle = oracle_se(n, rho)
    for t in range(trials):
        x = series_for(seed, n, rho, t)
        means[t] = x.mean()
        for j, (method, length) in enumerate(methods):
            if method == "oracle":
                lo, hi = means[t] + np.array([-Z, Z]) * oracle
                se = oracle
            else:
                res = bootstrap(x, length, method, draws, resample_rng(seed, n, rho, t, method, length))
                lo, hi, se = res.lower, res.upper, res.bootstrap_se
            endpoints[j,t] = [lo, hi]
            ses[j,t] = se
            writer.writerow([n, rho, t, method, length, means[t], lo, hi, se])
    summary = [describe(n, rho, method, length, endpoints[j], means, ses[j], oracle)
               for j, (method, length) in enumerate(methods)]
    hits = (endpoints[:,:,0] <= 0) & (0 <= endpoints[:,:,1])
    mbb = hits[methods.index(("moving",8))]
    fbb = hits[methods.index(("fixed",8))]
    contrasts = [paired(n,rho,"moving8_minus_iid",mbb,hits[0]),
                 paired(n,rho,"moving8_minus_fixed8",mbb,fbb)]
    return summary, contrasts


def draw_sensitivity(seed, trials, draws):
    rows = []
    for t in range(trials):
        x = series_for(seed, 128, .7, t)
        for b in sorted({199, draws, 1999}):
            res = bootstrap(x, 8, "moving", b, resample_rng(seed,128,.7,t,"moving",8))
            rows.append(dict(trial=t, draws=b, mean=res.mean, lower=res.lower, upper=res.upper))
    return rows


def run(out, trials, draws, seed):
    out.mkdir(parents=True, exist_ok=True)
    summary, contrasts = [], []
    with (out / "trials.csv.gz").open("wb") as binary:
        with GzipFile(filename="", fileobj=binary, mode="wb", mtime=0) as zipped:
            with TextIOWrapper(zipped, encoding="utf-8", newline="") as raw:
                writer = csv.writer(raw, lineterminator="\n")
                writer.writerow(RAW_FIELDS)
                for n in (64, 128, 256):
                    for rho in RHO:
                        cell, differences = study_cell(n, rho, trials, draws, seed, writer)
                        summary.extend(cell)
                        contrasts.extend(differences)
    write_csv(out / "summary.csv", summary)
    write_csv(out / "paired.csv", contrasts)
    write_csv(out / "draw_sensitivity.csv", draw_sensitivity(seed, min(trials, 400), draws))
    manifest = dict(seed=seed, trials=trials, draws=draws, numpy=np.__version__, python=platform.python_version(),
                    sizes=[64,128,256], rho=RHO, methods=METHODS, coverage=.95, raw_rows=12*12*trials)
    (out / "settings.json").write_text(json.dumps(manifest, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--trials", type=int, default=600)
    parser.add_argument("--draws", type=int, default=499)
    parser.add_argument("--seed", type=int, default=405119)
    args = parser.parse_args()
    if min(args.trials, args.draws) < 2 or args.seed < 0:
        parser.error("require trials and draws >=2 and seed >=0")
    run(args.out, args.trials, args.draws, args.seed)

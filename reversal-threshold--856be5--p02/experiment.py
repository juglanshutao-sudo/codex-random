"""Reproducible paired Monte Carlo comparisons, with all presentations archived."""
import csv
import gzip
import io
import itertools
import json
from dataclasses import asdict
from pathlib import Path

import numpy as np

from staircase import Design, Likelihood, reversal_estimate, simulate


def dump_csv(path, rows):
    rows = iter(rows)
    first = next(rows)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=first.keys())
        writer.writeheader()
        writer.writerow(first)
        writer.writerows(rows)


def dump_json(path, obj):
    path.write_text(json.dumps(obj, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def rate(rows, predicate):
    return sum(predicate(r) for r in rows) / len(rows)


def summarize(rows, threshold, n_boot, seed):
    valid = [r for r in rows if r["reversal_est"] is not None and r["mle_est"] is not None]
    s = dict(n=len(rows), paired=len(valid),
             interior_paired=sum(r["mle_status"] == "interior" for r in valid),
             reversal_missing=rate(rows, lambda r: r["reversal_est"] is None),
             mle_missing=rate(rows, lambda r: r["mle_est"] is None),
             lower_rate=rate(rows, lambda r: r["mle_status"] == "lower"),
             upper_rate=rate(rows, lambda r: r["mle_status"] == "upper"),
             any_blocked=rate(rows, lambda r: r["blocked"] > 0),
             boundary_trial_rate=rate(rows, lambda r: r["at_boundary"] / r["trials"]))
    for key in ["rev_bias","mle_bias","rev_rmse","mle_rmse","delta","ci_low","ci_high"]:
        s[key] = None
    if not valid:
        return s
    rev = np.array([r["reversal_est"] - threshold for r in valid])
    mle = np.array([r["mle_est"] - threshold for r in valid])
    rev_squared, mle_squared = rev**2, mle**2
    s.update(rev_bias=rev.mean(), mle_bias=mle.mean(),
             rev_rmse=np.sqrt(rev_squared.mean()), mle_rmse=np.sqrt(mle_squared.mean()))
    s["delta"] = s["mle_rmse"] - s["rev_rmse"]
    if len(valid) >= 2:
        rng = np.random.default_rng(seed)
        deltas = []
        for first in range(0, n_boot, 100):
            indices = rng.integers(len(valid), size=(min(100,n_boot-first),len(valid)))
            deltas.extend(np.sqrt(mle_squared[indices].mean(axis=1)) -
                          np.sqrt(rev_squared[indices].mean(axis=1)))
        s["ci_low"], s["ci_high"] = np.quantile(deltas, [.025,.975])
    return s


BASE_KEYS = ("low","high","start","slope","guess","lapse","discard")


def validate_config(c):
    template = json.loads(Path(__file__).with_name("study.json").read_text())
    if set(c) != set(template):
        raise ValueError("study configuration must contain exactly: " + ", ".join(template))
    for key in ["repetitions","bootstrap","seed","discard"]:
        if type(c[key]) != int:
            raise ValueError(f"{key} must be an integer")
    if c["repetitions"] < 1 or c["bootstrap"] < 1 or c["seed"] < 0:
        raise ValueError("study requires positive repetitions/bootstrap and nonnegative seed")
    for key in ["thresholds","budgets","steps","fit_multipliers"]:
        if not isinstance(c[key], list) or not c[key] or len(set(c[key])) != len(c[key]):
            raise ValueError(f"{key} must be a nonempty list of distinct values")
    if any(type(n) != int or n <= 0 for n in c["budgets"]):
        raise ValueError("budgets must contain positive integers")
    if any(not np.isfinite(m) or m <= 0 for m in c["fit_multipliers"]):
        raise ValueError("fit multipliers must be finite and positive")
    return [(Design(**{k:c[k] for k in BASE_KEYS},threshold=t,trials=n,step=h))
            for t,n,h in itertools.product(c["thresholds"],c["budgets"],c["steps"])]


def run_study(c, out):
    designs = validate_config(c)
    out.mkdir(parents=True, exist_ok=True)
    dump_json(out/"config.json", c)
    runs, summary = [], []
    raw_fields = ["cell", "rep", "trial", "level", "correct", "command", "move", "blocked", "reversal"]
    with (out/"trials.csv.gz").open("wb") as raw:
        # Fixed mtime and empty archive name allow byte-for-byte regeneration.
        with gzip.GzipFile(fileobj=raw, mode="wb", filename="", mtime=0) as compressed:
            with io.TextIOWrapper(compressed, encoding="utf-8", newline="") as stream:
                writer = csv.writer(stream)
                writer.writerow(raw_fields)
                for cell, d in enumerate(designs):
                    fits = {m:Likelihood(d, m*d.slope) for m in c["fit_multipliers"]}
                    group = {m:[] for m in fits}
                    for rep in range(c["repetitions"]):
                        seed = c["seed"] + cell*c["repetitions"] + rep
                        trial = simulate(d, seed)
                        writer.writerows((cell,rep,r.trial,r.level,r.correct,r.command,r.move,r.blocked,r.reversal) for r in trial)
                        nturn, rev = reversal_estimate(trial, d.discard)
                        base = dict(cell=cell,rep=rep,seed=seed,threshold=d.threshold,trials=d.trials,
                                    step=d.step,reversals=nturn,reversal_est=rev,
                                    blocked=sum(r.blocked for r in trial),
                                    at_boundary=sum(r.level in (d.low,d.high) for r in trial))
                        for m, estimator in fits.items():
                            estimate, status, _ = estimator.fit(trial)
                            entry = dict(**base,fit_multiplier=m,mle_est=estimate,mle_status=status)
                            group[m].append(entry)
                            runs.append(entry)
                    for m, results in group.items():
                        summary.append(dict(cell=cell,threshold=d.threshold,trials=d.trials,step=d.step,
                                            fit_multiplier=m, **summarize(results,d.threshold,c["bootstrap"],c["seed"]+cell)))
    dump_csv(out/"replicates.csv", runs)
    dump_csv(out/"summary.csv", summary)
    return summary


def run_trace(d, fit_slope, seed, out):
    trials = simulate(d, seed)
    count, rev = reversal_estimate(trials, d.discard)
    model = Likelihood(d, fit_slope)
    estimate, status, profile = model.fit(trials)
    result = dict(seed=seed,design=asdict(d),fit_slope=fit_slope,reversals=count,
                  reversal_est=rev,mle_est=estimate,mle_status=status)
    out.mkdir(parents=True, exist_ok=True)
    dump_csv(out/"trials.csv", (asdict(r) for r in trials))
    dump_csv(out/"profile.csv", (dict(threshold=x,relative_loglik=v-profile.max()) for x,v in zip(model.grid,profile)))
    dump_json(out/"result.json", result)
    return result, trials, model.grid, profile

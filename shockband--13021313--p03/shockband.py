"""Causal one-day interval forecasts on matched synthetic demand paths."""
import argparse
import csv
import gzip
import io
import json
from math import sqrt
from pathlib import Path
from statistics import NormalDist

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

PRIOR, DAYS = 199, 280
SCENARIOS = ("stable", "rise", "fall", "pulse", "weekly")
METRICS = ("coverage", "width", "score")
Z95 = NormalDist().inv_cdf(.95)
BASE_PHASES = {
    "first": (0, 1), "shock_week": (0, 7), "early": (7, 49),
    "middle": (49, 199), "settled": (199, 280), "all": (0, 280)
}
CONTRASTS = [("rolling49", "fixed49"), ("rolling19", "fixed199"),
             ("rolling199", "fixed199"), ("calendar49", "rolling49"),
             ("rolling19", "rolling199")]


def design(scenario):
    """Calendar, observable calendar multiplier, and total innovation scale."""
    t = np.arange(-PRIOR, DAYS)
    weekend = t % 7 >= 5  # Day 0 is Monday.
    calendar = np.where(weekend, 3., 1.) if scenario == "weekly" else np.ones(t.size)
    high = {"rise": t >= 0, "fall": t < 0, "pulse": (t >= 0) & (t < 7)}
    if scenario not in SCENARIOS:
        raise ValueError(f"unknown scenario {scenario}")
    regime = np.where(high.get(scenario, np.zeros_like(t, dtype=bool)), 3., 1.)
    return 100 + 10 * np.sin(2 * np.pi * t / 7), calendar, calendar * regime


def quantile_rank(window):
    """Zero-based index of ceil(.9*(w+1))-th order statistic; exact integer math."""
    k = (9 * (window + 1) + 9) // 10
    if not 1 <= k <= window:
        raise ValueError("window too small for a finite 90% interval")
    return k - 1


def radius(scores, window, update):
    """Input (paths, calibration+test). Return (paths, test), before current score."""
    if scores.ndim != 2 or window > PRIOR or scores.shape[1] <= PRIOR:
        raise ValueError("invalid calibration tape")
    index = quantile_rank(window)
    if update:
        windows = sliding_window_view(scores[:, PRIOR-window:-1], window, axis=1)
        return np.partition(windows, index, axis=-1)[:, :, index].copy()
    calibration = scores[:, PRIOR-window:PRIOR]
    held = np.partition(calibration, index, axis=1)[:, index:index+1]
    return np.broadcast_to(held, (scores.shape[0], scores.shape[1] - PRIOR))


def bands(scores, calendar, scale):
    for window in (49, 199):
        yield f"fixed{window}", radius(scores, window, False)
    for window in (19, 49, 199):
        yield f"rolling{window}", radius(scores, window, True)
    yield "calendar49", radius(scores / calendar, 49, True) * calendar[PRIOR:]
    yield "oracle", np.broadcast_to(Z95 * scale[PRIOR:], scores[:, PRIOR:].shape)


def metrics(absolute_error, half):
    return (absolute_error <= half, 2 * half, 2 * half + 20 * np.maximum(absolute_error-half, 0.))


def estimate(x):
    mean = float(np.mean(x))
    se = float(np.std(x, ddof=1)) / sqrt(len(x))
    return (mean, se, mean - 1.96 * se, mean + 1.96 * se)


def csv_file(path, headings):
    """Open plain or deterministic gzipped CSV. Caller closes the returned handle."""
    if path.suffix == ".gz":
        # GzipFile owns and closes the file when it opens the filename itself.
        handle = io.TextIOWrapper(gzip.GzipFile(filename=path, mode="wb", mtime=0),
                                  encoding="utf-8", newline="")
    else:
        handle = path.open("w", encoding="utf-8", newline="")
    writer = csv.writer(handle, lineterminator="\n")
    writer.writerow(headings)
    return handle, writer


def simulate(output, paths=384, seed=130213):
    if paths < 2 or seed < 0:
        raise ValueError("at least two paths and a nonnegative seed are required")
    output.mkdir(parents=True, exist_ok=True)
    rng = np.random.Generator(np.random.PCG64(seed))
    tape = rng.standard_normal((paths, PRIOR + DAYS))
    np.save(output / "innovations.npy", tape, allow_pickle=False)
    from contextlib import ExitStack
    with ExitStack() as files:
        def table(name, headings):
            handle, writer = csv_file(output / name, headings)
            files.enter_context(handle)
            return writer
        raw = table("path_metrics.csv.gz", ["scenario","phase","method","path",*METRICS])
        stathead = ["metric","mean","se","lo95","hi95"]
        summary = table("summary.csv", ["scenario","phase","method",*stathead])
        contrasts = table("contrasts.csv", ["scenario","phase","method","baseline",*stathead])
        daily = table("daily.csv", ["scenario","day","method",*stathead])
        trace = table("example.csv", ["scenario","day","method","demand","center","lower","upper"])
        for scenario in SCENARIOS:
            center, calendar, scale = design(scenario)
            error = np.abs(tape * scale)
            obs = center + tape[0] * scale
            masks = {k: slice(a,b) for k,(a,b) in BASE_PHASES.items()}
            if scenario == "weekly":
                masks.update(weekdays=np.arange(DAYS)%7 < 5, weekends=np.arange(DAYS)%7 >= 5)
            means = {}
            for name, half in bands(error, calendar, scale):
                measurements = metrics(error[:,PRIOR:], half)
                for phase, mask in masks.items():
                    vals = np.column_stack([m[:,mask].mean(axis=1) for m in measurements])
                    means[phase,name] = vals
                    raw.writerows((scenario,phase,name,i,*row) for i,row in enumerate(vals))
                    for j, metric in enumerate(METRICS):
                        summary.writerow((scenario,phase,name,metric,*estimate(vals[:,j])))
                for day in range(DAYS):
                    for metric, data in zip(METRICS, measurements):
                        daily.writerow((scenario,day,name,metric,*estimate(data[:,day])))
                    mu, h = center[PRIOR+day], half[0,day]
                    trace.writerow((scenario,day,name,obs[PRIOR+day],mu,mu-h,mu+h))
            for (name,base) in CONTRASTS:
                for phase in masks:
                    values = means[phase,name] - means[phase,base]
                    for j, metric in enumerate(METRICS):
                        contrasts.writerow((scenario,phase,name,base,metric,*estimate(values[:,j])))
    (output / "config.json").write_text(json.dumps({
        "paths":paths, "seed":seed, "calibration_days":PRIOR, "evaluation_days":DAYS,
        "target":0.9, "scenarios":SCENARIOS, "generator":"numpy.random.PCG64",
        "numpy":np.__version__, "innovations_shape":list(tape.shape),
        "units":"continuous demand units per day", "day_zero":"Monday"
    },indent=2)+"\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="directory for experiment tables")
    parser.add_argument("--paths", type=int, default=384)
    parser.add_argument("--seed", type=int, default=130213)
    args = parser.parse_args()
    if args.paths < 2 or args.seed < 0:
        parser.error("paths must be >=2 and seed must be >=0")
    simulate(args.output, args.paths, args.seed)
    print(f"{args.paths} matched paths × {len(SCENARIOS)} scenarios; tables in {args.output}")

if __name__ == "__main__":
    main()

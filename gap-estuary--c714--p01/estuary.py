"""Reproducible synthetic calendar experiment. Frequencies use cycles/day."""
import argparse
import csv
import json
import math
import sys
from itertools import product
from pathlib import Path

import numpy as np

GRID = np.linspace(.10, .90, 321)
TRUE_FREQUENCIES = (.730, .7271)
NOISE_LEVELS = (.45, 1.20)
JITTERS = (0., .005, .25)
SEED = 714
TIE_TOL = 1e-10


def random_inputs(seed, trial, n):
    phase_seq, noise_seq, timing_seq = np.random.SeedSequence([seed, trial]).spawn(3)
    phase = np.random.default_rng(phase_seq).uniform(0, 2*np.pi)
    noise = np.random.default_rng(noise_seq).standard_normal(n)
    offsets = np.random.default_rng(timing_seq).uniform(-1, 1, n)
    offsets[[0, -1]] = 0
    return phase, noise, offsets


def simulation(t, truth, sigma, phase, error):
    return 3. + np.sin(2*np.pi*truth*t + phase) + sigma*error


def calendar_input(path):
    with path.open(newline="") as stream:
        reader = csv.DictReader(stream)
        if "day" not in (reader.fieldnames or ()):
            raise ValueError("calendar CSV requires a day column")
        t = np.array([float(row["day"]) for row in reader])
    if len(t) < 5 or not np.all(np.isfinite(t)) or np.any(np.diff(t) <= 0):
        raise ValueError("supply at least five strictly increasing finite observation days")
    return t


def projector(t):
    # Subtract the mean of both basis columns to project out the fitted constant.
    # Use truncated SVD to discard the numerical sine column at the regular Nyquist frequency.
    angles = 2*np.pi * GRID[:, None] * (t-t[0])
    x = np.stack((np.cos(angles), np.sin(angles)), axis=-1)
    x -= x.mean(axis=1, keepdims=True)
    u, s, _ = np.linalg.svd(x, full_matrices=False)
    scale = np.maximum(s[:, :1], math.sqrt(len(t)))
    return u * (s > 1e-12*scale)[:, None, :]


def centered_variation(y):
    """Remove a representable origin before estimating the small mean variation."""
    # The computed mean of repeated binary floats can differ from the input.
    if np.all(y == y[0]):
        raise ValueError("the observation variance must be finite and nonzero")
    relative = y-y[0]
    centered = relative-relative.mean()
    energy = centered @ centered
    if energy == 0 or not np.isfinite(energy):
        raise ValueError("the observation variance must be finite and nonzero")
    return centered, energy


def powers(basis, y):
    centered, energy = centered_variation(y)
    coef = np.einsum("fni,n->fi", basis, centered)
    return np.sum(coef**2, axis=1) / energy


def window(t, freq):
    return np.abs(np.exp(2j*np.pi * np.asarray(freq)[..., None] * (t-t[0])).mean(axis=-1))**2


def classify(power, truth, span):
    resolution = 1/span
    if not GRID[0] <= truth <= GRID[-1] or abs(2*truth-1) <= 2*resolution:
        raise ValueError("truth must lie in [0.10, 0.90] with disjoint truth and reflection bands")
    if resolution < (GRID[1]-GRID[0]):
        raise ValueError("calendar span exceeds this search grid's resolving capacity")
    best = GRID[power.max()-power <= TIE_TOL]
    estimate = None if np.ptp(best) > resolution else float((best[0]+best[-1])/2)
    reflection = 1-truth
    near_true = abs(GRID-truth) <= resolution
    near_alias = abs(GRID-reflection) <= resolution
    if estimate is None:
        outcome = "ambiguous"
    elif abs(estimate-truth) <= resolution:
        outcome = "hit"
    elif abs(estimate-reflection) <= resolution:
        outcome = "reflection"
    else:
        outcome = "other"
    return {"outcome": outcome, "estimate": estimate,
            "absolute_error": None if estimate is None else abs(estimate-truth),
            "best_low": float(best[0]), "best_high": float(best[-1]), "n_best": len(best),
            "peak_power": float(power.max()),
            "band_margin": float(power[near_true].max()-power[near_alias].max())}


def write_csv(path, records):
    with path.open("w", newline="") as stream:
        rows = iter(records)
        first = next(rows)
        writer = csv.DictWriter(stream, fieldnames=first.keys())
        writer.writeheader()
        writer.writerow(first)
        writer.writerows(rows)


def write_json(path, obj):
    path.write_text(json.dumps(obj, indent=2, allow_nan=False)+"\n")


def new_output(path):
    if path.exists() and (not path.is_dir() or any(path.iterdir())):
        raise ValueError(f"output must be a new or empty directory: {path}")
    path.mkdir(parents=True, exist_ok=True)


def wilson(values):
    n = len(values)
    p = np.mean(values)
    z = 1.959963984540054
    denominator = 1+z*z/n
    mid = (p+z*z/(2*n))/denominator
    half = z*math.sqrt(p*(1-p)/n + z*z/(4*n*n))/denominator
    return [max(0., float(mid-half)), min(1., float(mid+half))]


def primary(rows):
    selected = [r for r in rows if r["truth"] == .73 and r["sigma"] == .45]
    daily = sorted((r for r in selected if r["jitter"] == 0), key=lambda r:r["trial"])
    moved = sorted((r for r in selected if r["jitter"] == .25), key=lambda r:r["trial"])
    hit = np.array([r["outcome"] == "hit" for r in moved], dtype=float)
    gain = hit - [float(r["outcome"] == "hit") for r in daily]
    # Chunk bootstrap to bound memory on longer user-specified runs.
    rng = np.random.default_rng(1714)
    boot = np.concatenate([rng.choice(gain, (100,len(gain))).mean(axis=1) for _ in range(100)])
    ambiguous = sum(r["outcome"] == "ambiguous" for r in daily)
    return {"n_pairs": len(hit), "regular_ambiguous": ambiguous,
            "jitter_hit_rate": float(hit.mean()), "jitter_hit_wilson95": wilson(hit),
            "paired_gain": float(gain.mean()), "paired_gain_bootstrap95": np.quantile(boot,[.025,.975]).tolist(),
            "thresholds_met": bool(ambiguous == len(hit) and hit.mean() >= .8 and gain.mean() >= .7)}


def run_study(args):
    rows = []
    for trial in range(args.trials):
        phase, errors, offsets = random_inputs(args.seed, trial, 33)
        for jitter in JITTERS:
            t = np.arange(33.) + jitter*offsets
            basis = projector(t)
            w = float(window(t, 1))
            for truth, sigma in product(TRUE_FREQUENCIES, NOISE_LEVELS):
                y = simulation(t, truth, sigma, phase, errors)
                result = classify(powers(basis,y), truth, np.ptp(t))
                rows.append({"seed": args.seed, "trial": trial, "truth": truth, "sigma": sigma,
                             "jitter": jitter, "window_daily": w, **result})
    summary = []
    for truth, sigma, jitter in product(TRUE_FREQUENCIES, NOISE_LEVELS, JITTERS):
        group = [r for r in rows if (r["truth"],r["sigma"],r["jitter"]) == (truth,sigma,jitter)]
        counts = {name: sum(r["outcome"] == name for r in group)
                  for name in ("hit","ambiguous","reflection","other")}
        errors = [r["absolute_error"] for r in group if r["estimate"] is not None]
        summary.append({"truth": truth, "sigma": sigma, "jitter": jitter, **counts,
                        "resolved_median_abs_error": float(np.median(errors)) if errors else None,
                        "mean_window_daily": float(np.mean([r["window_daily"] for r in group])),
                        "median_band_margin": float(np.median([r["band_margin"] for r in group]))})
    result = {"seed": args.seed, "registered_run": args.seed == SEED and args.trials == 64,
              **primary(rows)}
    new_output(args.out)
    write_csv(args.out/"trials.csv", rows)
    write_csv(args.out/"conditions.csv", summary)
    write_json(args.out/"primary.json", result)
    print(json.dumps(result, indent=2))


def run_case(args):
    t = calendar_input(args.calendar) if args.calendar else np.arange(33.)
    phase, errors, offsets = random_inputs(args.seed, args.trial, len(t))
    jitter = None if args.calendar else (.25 if args.jitter is None else args.jitter)
    if jitter is not None:
        t += jitter*offsets
    y = simulation(t, args.truth, args.sigma, phase, errors)
    power = powers(projector(t), y)
    result = {"seed": args.seed, "trial": args.trial, "truth": args.truth, "sigma": args.sigma,
              "calendar": "supplied" if args.calendar else "daily-with-interior-jitter",
              "jitter": jitter, "n_visits": len(t), "span_days": float(np.ptp(t)), "phase": phase,
              "window_daily": float(window(t,1)), **classify(power,args.truth,np.ptp(t))}
    new_output(args.out)
    write_json(args.out/"case.json", result)
    write_csv(args.out/"observations.csv", ({"day": day, "value": val} for day,val in zip(t,y)))
    write_csv(args.out/"periodogram.csv", ({"cycles_per_day": f,"power": p} for f,p in zip(GRID,power)))
    offsets_grid = np.linspace(0,1.5,601)
    write_csv(args.out/"window.csv", ({"offset_cycles_per_day": f, "window_power": w}
                                      for f,w in zip(offsets_grid,window(t,offsets_grid))))
    print(json.dumps(result, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    study = sub.add_parser("study", help="run paired schedule benchmark")
    study.add_argument("--trials", type=int, default=64)
    case = sub.add_parser("case", help="synthesize and inspect one calendar")
    timing = case.add_mutually_exclusive_group()
    timing.add_argument("--calendar", type=Path, help="CSV containing observation times in column day")
    timing.add_argument("--jitter", type=float, help="maximum interior offset in days, default 0.25")
    case.add_argument("--truth", type=float, default=.73)
    case.add_argument("--sigma", type=float, default=.45)
    case.add_argument("--trial", type=int, default=0)
    for cmd in (study,case):
        cmd.add_argument("--seed", type=int, default=SEED)
        cmd.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.seed < 0:
            raise ValueError("seed must be nonnegative")
        if args.command == "study":
            if args.trials < 1:
                raise ValueError("trials must be positive")
            run_study(args)
        else:
            if args.trial < 0 or not math.isfinite(args.sigma) or args.sigma < 0:
                raise ValueError("trial and noise SD must be finite and nonnegative")
            if args.jitter is not None and not 0 <= args.jitter < .5:
                raise ValueError("interior jitter must lie in [0,0.5)")
            run_case(args)
    except (ValueError, OSError) as exc:
        parser.exit(2,f"estuary: {exc}\n")


if __name__ == "__main__":
    main()

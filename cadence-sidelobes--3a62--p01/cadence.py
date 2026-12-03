#!/usr/bin/env python3
"""Design and compare quantized observation schedules with a fixed frequency estimator."""
import argparse
import csv
import json
import math
import os
from functools import lru_cache
from pathlib import Path
import random
import shutil
import sys
import tempfile

import numpy as np

T = 240
N = 97
FFT = 1920
GROUPS = 4
BUDGET = 64
TRIALS = 256
WINDOW_BINS = np.arange(16, FFT // 2 + 1)
DESIGNS = ("alternating", "random", "selected")
SCENARIOS = ("complete", "skip19")
TIE_POWER_ATOL = 1e-12  # absolute tolerance in fraction of observed variance


def read_times(gaps):
    if not isinstance(gaps, list) or len(gaps) != N - 1:
        raise ValueError("expected a JSON array of exactly 96 gaps")
    if any(type(x) is not int or x not in (2, 3) for x in gaps):
        raise ValueError("each gap must be an integer 2 or 3")
    if gaps.count(2) != 48:
        raise ValueError("expected 48 gaps of 2 and 48 gaps of 3")
    times = np.r_[0, np.cumsum(gaps)]
    drift = times - 2.5 * np.arange(N)
    bad = np.flatnonzero(np.abs(drift) > 2)
    if bad.size:
        i = bad[0]
        raise ValueError(f"drift {drift[i]:+g} exceeds ±2 at exposure index {i}")
    return times


@lru_cache(maxsize=None)
def completions(remaining, drift2):
    """Count valid paths on the doubled drift lattice, including the final return."""
    if abs(drift2) > 4 or abs(drift2) > remaining:
        return 0
    if remaining == 0:
        return int(drift2 == 0)
    return completions(remaining - 1, drift2 - 1) + completions(remaining - 1, drift2 + 1)


def schedule(rng):
    drift2 = 0
    gaps = []
    for remaining in range(96, 0, -1):
        short_paths = completions(remaining - 1, drift2 - 1)
        take_short = rng.randrange(completions(remaining, drift2)) < short_paths
        gaps.append(2 if take_short else 3)
        drift2 += -1 if take_short else 1
    return read_times(gaps)


def window(times):
    train = np.zeros(FFT)
    train[times] = 1
    return np.abs(np.fft.rfft(train)[WINDOW_BINS] / len(times)) ** 2


def detector(times, values, keep, bins):
    """Project centered values onto centered cos/sin pairs using FFT sufficient statistics."""
    values = np.asarray(values, dtype=float)
    if np.any(keep.sum(axis=1) < 4):
        raise ValueError("at least four observations per trial are required")
    bins = np.sort(bins)
    count = keep.sum(axis=1, keepdims=True)
    centered = keep * (values - (keep * values).sum(axis=1, keepdims=True) / count)
    variation = (centered**2).sum(axis=1, keepdims=True)
    constant = np.max(values, axis=1, where=keep, initial=-np.inf) == np.min(
        values, axis=1, where=keep, initial=np.inf)
    if constant.any() or np.any(variation <= np.finfo(float).tiny):
        raise ValueError("constant observations do not identify a frequency")
    train = np.zeros((len(values), FFT))
    train[:, times] = keep
    exposure = np.fft.fft(train, axis=1)
    a = exposure[:, bins]
    twice = exposure[:, 2*bins]
    cos_sum, sin_sum = a.real, -a.imag
    cc = (count + twice.real) / 2 - cos_sum**2 / count
    ss = (count - twice.real) / 2 - sin_sum**2 / count
    cs = -twice.imag / 2 - cos_sum * sin_sum / count
    train[:, times] = centered
    spectrum = np.fft.rfft(train, axis=1)[:, bins]
    yc, ys = spectrum.real, -spectrum.imag
    det = cc * ss - cs**2
    regular = det > np.finfo(float).eps * count**2 * 16
    numerator = ss*yc**2 - 2*cs*yc*ys + cc*ys**2
    gain = np.empty_like(det)
    np.divide(numerator, det, where=regular, out=gain)
    # Singular harmonic columns can still explain variance. Compute these rare
    # fits directly. Taking the integer phase modulo FFT keeps exact repeats equal.
    for trial, index in np.argwhere(~regular):
        observed = keep[trial]
        phase = 2*np.pi*((times[observed]*bins[index]) % FFT)/FFT
        design = np.column_stack([np.ones(phase.size), np.cos(phase), np.sin(phase)])
        response = centered[trial, observed]
        coefficients = np.linalg.lstsq(design, response, rcond=None)[0]
        fitted = design @ coefficients
        gain[trial, index] = fitted @ fitted
    power = gain / variation
    # Sorted bins make the first numerically co-maximal model the lowest frequency.
    tied = power >= power.max(axis=1, keepdims=True) - TIE_POWER_ATOL
    best = np.argmax(tied, axis=1)
    return bins[best] / FFT, power[np.arange(len(values)), best]


def choose_schedules(group, seed):
    rng = random.Random((seed << 8) + group)
    candidates = [schedule(rng) for _ in range(BUDGET)]
    scores = [float(max(window(t))) for t in candidates]
    chosen = int(np.argmin(scores))
    return [read_times([2, 3]*48), candidates[0], candidates[chosen]], scores, chosen


def injection(group, seed, band):
    rng = np.random.default_rng(np.random.SeedSequence([seed, group, 197]))
    true = rng.uniform(band[0]+.005, band[1]-.005, TRIALS)
    phase = rng.uniform(0, 2*np.pi, TRIALS)
    noise = rng.normal(0, 1.7, (TRIALS, N))
    keep = np.ones((TRIALS, N), dtype=bool)
    for mask in keep:
        mask[rng.choice(np.arange(1, N-1), 19, replace=False)] = False
    return true, phase, noise, keep


def compare(hits):
    """Bootstrap complete paired trial vectors within each fixed design group."""
    rng = np.random.default_rng(991)
    draws = rng.integers(0, TRIALS, (4000, GROUPS, TRIALS))
    comparisons = {}
    groups = np.arange(GROUPS)[None, :, None]
    for s, scenario in enumerate(SCENARIOS):
        comparisons[scenario] = {}
        for d, baseline in enumerate(DESIGNS[:2]):
            diffs = hits[:, s, 2].astype(int) - hits[:, s, d].astype(int)
            samples = diffs[groups, draws].mean(axis=(1, 2))
            ci = np.quantile(samples, [.025, .975]).tolist()
            comparisons[scenario][baseline] = {
                "difference": float(diffs.mean()), "paired_95": ci,
                "selected_only": int(np.sum(diffs == 1)),
                "baseline_only": int(np.sum(diffs == -1)),
            }
    return comparisons


def save_csv(path, columns, rows):
    with path.open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(columns)
        writer.writerows(rows)


def simulate(out, seed, band, tick):
    bins = np.arange(math.ceil(band[0]*FFT), math.floor(band[1]*FFT)+1)
    hits = np.zeros((GROUPS, 2, 3, TRIALS), dtype=bool)
    inputs, times_rows, window_rows, candidates, recoveries = {}, [], [], [], []
    peaks = np.zeros((GROUPS, 3))
    for g in range(GROUPS):
        schedules, scores, chosen = choose_schedules(g, seed)
        candidates.extend((g, i, score, int(i == chosen)) for i, score in enumerate(scores))
        true, phase, noise, skip = injection(g, seed, band)
        for key, value in dict(true=true, phase=phase, noise=noise, skip_keep=skip).items():
            inputs[f"g{g}_{key}"] = value
        for d, (name, t) in enumerate(zip(DESIGNS, schedules)):
            win = window(t)
            peaks[g, d] = max(win)
            times_rows.extend((g, name, i, int(x), float(x*tick), float(x-2.5*i)) for i, x in enumerate(t))
            window_rows.extend((g, name, k/FFT, w) for k, w in zip(WINDOW_BINS, win))
            values = 3 + np.cos(2*np.pi*true[:, None]*t + phase[:, None]) + noise
            for s, keep in enumerate((np.ones_like(skip), skip)):
                estimate, power = detector(t, values, keep, bins)
                hits[g, s, d] = np.abs(estimate - true) <= 1/T
                recoveries.extend((g, i, name, SCENARIOS[s], float(true[i]), float(estimate[i]),
                                   float(power[i]), int(hits[g, s, d, i])) for i in range(TRIALS))
    save_csv(out/"schedules.csv", ["group", "schedule", "exposure", "tick", "seconds", "drift_tick"], times_rows)
    save_csv(out/"windows.csv", ["group", "schedule", "cycles_per_tick", "window_power"], window_rows)
    save_csv(out/"candidates.csv", ["group", "candidate", "peak_window_power", "chosen"], candidates)
    save_csv(out/"recoveries.csv", ["group", "trial", "schedule", "scenario", "true_freq", "peak_freq",
                                   "peak_fraction_variance", "recovered"], recoveries)
    np.savez_compressed(out/"paired_inputs.npz", **inputs)
    rates = hits.mean(axis=(0, 3))
    pairs = compare(hits)
    mean_peak = peaks.mean(axis=0)
    result = dict(seed=seed, tick_seconds=tick, band=list(band), groups=GROUPS,
                  candidates_per_group=BUDGET, trials_per_group=TRIALS,
                  versions={"python":sys.version.split()[0], "numpy":np.__version__},
                  mean_peak_window_power=dict(zip(DESIGNS, mean_peak)),
                  recovery_rate={s:dict(zip(DESIGNS, r)) for s, r in zip(SCENARIOS, rates)},
                  paired_comparisons=pairs,
                  design_goal=bool(np.all(mean_peak[2] <= .75 * mean_peak[:2])),
                  recovery_goals={s:all(v["paired_95"][0] > 0 for v in pairs[s].values()) for s in SCENARIOS})
    (out/"summary.json").write_text(json.dumps(result, indent=2) + "\n")
    return result


def parse_options():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    run = sub.add_parser("run", help="simulate all matched cases and save raw data")
    run.add_argument("--out", type=Path, required=True, help="new output directory")
    run.add_argument("--seed", type=int, default=73104)
    run.add_argument("--band", type=float, nargs=2, default=(.03, .46), metavar=("LOW", "HIGH"),
                     help="search band in cycles/tick (injections have 0.005 margins)")
    run.add_argument("--tick-seconds", type=float, default=1., help="physical seconds per tick")
    inspect = sub.add_parser("inspect", help="validate 96 integer gaps and score the window")
    inspect.add_argument("gaps", type=Path, help="JSON array of 48 twos and 48 threes")
    return parser.parse_args()


def main():
    args = parse_options()
    try:
        if args.action == "inspect":
            times = read_times(json.loads(args.gaps.read_text()))
            w = window(times)
            print(json.dumps({"exposures": N, "span_ticks": int(times[-1]),
                              "max_abs_drift": float(max(abs(times - 2.5*np.arange(N)))),
                              "peak_window_power": float(max(w)),
                              "peak_offset_cycles_per_tick": WINDOW_BINS[np.argmax(w)]/FFT}, indent=2))
            return 0
        lo, hi = args.band
        if not (0 < lo < hi < .5 and hi-lo > .01):
            raise ValueError("band must lie inside (0, 0.5) and be wider than 0.01 cycles/tick")
        if not 0 <= args.seed < 2**32:
            raise ValueError("seed must be an integer in [0, 2^32)")
        if not math.isfinite(args.tick_seconds) or not 0 < args.tick_seconds <= sys.float_info.max/T:
            raise ValueError("tick-seconds must be positive and keep the span finite")
        if args.out.exists() or args.out.is_symlink():
            raise ValueError(f"choose a new output path; already exists: {args.out}")
        if not args.out.parent.is_dir():
            raise ValueError(f"output parent directory does not exist: {args.out.parent}")
        scratch = Path(tempfile.mkdtemp(dir=args.out.parent, prefix=".cadence-"))
        try:
            result = simulate(scratch, args.seed, args.band, args.tick_seconds)
            os.rename(scratch, args.out)
        finally:
            if scratch.exists():
                shutil.rmtree(scratch)
        print(json.dumps(result, indent=2))
    except (OSError, ValueError) as error:
        print(f"cadence: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

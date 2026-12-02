"""Regenerate all paired synthetic observations and blind recovery results."""
import argparse
from collections import Counter, defaultdict
import csv
from pathlib import Path

import numpy as np

from pulse import METHODS, classify, diagnose, window_power


def generated_trials(seeds=range(1001, 1025)):
    for seed in seeds:
        rng = np.random.default_rng(seed)
        nights = np.sort(rng.choice(30, 20, replace=False))
        offsets = rng.uniform(-1, 1, len(nights))
        truth = rng.uniform(.60, .82)
        phase = rng.uniform(0, 2*np.pi)
        noise = rng.standard_normal(len(nights))
        for jitter in (0., .03, .30):
            times = nights + jitter * offsets
            signal = np.sin(2*np.pi*truth*times + phase)
            for sigma in (.35, .90):
                for bias in (0., 5.):
                    values = bias + signal + sigma*noise
                    yield (seed, jitter, sigma, bias), truth, times, values


def write_csv(path, fields, rows):
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(fields)
        writer.writerows(rows)


def run(out):
    out.mkdir(parents=True, exist_ok=True)
    obs, trials = [], []
    counts = defaultdict(Counter)
    group = ("seed", "jitter", "sigma", "bias")
    for ident, truth, t, y in generated_trials():
        obs.extend((*ident, float(day), float(value)) for day, value in zip(t, y))
        results = diagnose(t, y)
        span = float(np.ptp(t))
        window = window_power(t)
        for method in METHODS:
            r = results[method]
            label = classify(r, truth, span)
            counts[(*ident[1:], method)][label] += 1
            err = "" if label == "ambiguous" else abs(r["peak"] - truth)
            trials.append((*ident, method, truth, span, window, r["peak"], r["runner"],
                           r["peak_power"], r["runner_power"], "|".join(map(str, r["tied_peaks"])),
                           err, label))
    write_csv(out / "observations.csv", (*group, "time_days", "value"), obs)
    write_csv(out / "trials.csv", (*group, "method", "truth", "span_days", "window_at_1",
                                   "peak", "runner", "power", "runner_power", "tied_peaks",
                                   "unique_abs_error", "class"), trials)
    classes = ("recovered", "daily_alias", "other", "ambiguous")
    write_csv(out / "counts.csv", (*group[1:], "method", *classes),
              [(*key, *(count[k] for k in classes)) for key, count in counts.items()])
    print(f"{len(obs)} observations, {len(trials)} method results, {len(counts)} summaries")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    run(parser.parse_args().out)

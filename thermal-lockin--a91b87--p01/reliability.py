"""Held-out paired trials relating fit precision, clock bias and inverse accuracy."""
import argparse
from collections import defaultdict
import csv
import gzip
import io
import itertools
import math
from pathlib import Path

import numpy as np

from lockin import METHODS
from study import KAPPA, PERIOD, DAMPING_DEPTH, simulate

SEED = 31987
TRIALS = 128
SPACINGS = (.1, 1., 3., 4., 5., 6., 7.2)


def precision_score(times, temperatures, period):
    """Weaker fitted amplitude in units of its worst sinusoidal coefficient SE."""
    angles = math.tau * times / period
    design = np.column_stack([np.ones(len(times)), np.cos(angles), np.sin(angles)])
    if len(times) <= 3 or np.linalg.matrix_rank(design, tol=1e-12) < 3:
        return None
    centered = (temperatures - temperatures[:, :1]).T
    coeffs = np.linalg.lstsq(design, centered, rcond=1e-12)[0]
    residual = centered - design @ coeffs
    residual_sd = np.sqrt(np.sum(residual**2, axis=0) / (len(times) - 3))
    cov = np.linalg.inv(design.T @ design)
    worst_se = residual_sd * np.sqrt(max(cov[1, 1], cov[2, 2]))
    amplitudes = np.hypot(coeffs[1], coeffs[2])
    with np.errstate(divide="ignore", invalid="ignore"):
        scores = amplitudes / worst_se
    if np.any(np.isnan(scores)):
        return None
    return float(np.min(scores))


def band(score):
    if score is None:
        return "unscored"
    return "low" if score < 3 else "middle" if score < 8 else "high"


def generate(folder):
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / "reliability-trials.csv.gz").open("wb") as stream:
        with gzip.GzipFile(filename="", fileobj=stream, mode="wb", mtime=0) as compressed:
            with io.TextIOWrapper(compressed, encoding="utf8", newline="") as f:
                raw = csv.writer(f)
                raw.writerow(["q", "noise_K", "samples_per_cycle", "clock_min", "seed", "trial",
                              "weaker_fit_score", "score_band", *METHODS[:3]])
                for q, sigma, n, clock in itertools.product(SPACINGS, (.15, .6), (4, 24), (0, 10, 60)):
                    for i in range(TRIALS):
                        t, y, results = simulate(KAPPA, PERIOD, 0., q * DAMPING_DEPTH, 4,
                                                 n, sigma, clock * 60, 18., 24., SEED, i)
                        score = precision_score(t, y, PERIOD)
                        raw.writerow([q, sigma, n, clock, SEED, i, score, band(score),
                                      *(results[m][0] for m in METHODS[:3])])


def summarize(folder):
    counts = defaultdict(lambda: [0, 0, 0])
    with gzip.open(folder / "reliability-trials.csv.gz", "rt") as f:
        for row in csv.DictReader(f):
            assert band(float(row["weaker_fit_score"])) == row["score_band"]
            for method in METHODS[:3]:
                value = row[method]
                success = bool(value) and abs(float(value) / KAPPA - 1) <= .15
                groups = [(row["clock_min"], row["score_band"], "all", method),
                          (row["clock_min"], row["score_band"], row["q"], method)]
                for key in groups:
                    entry = counts[key]
                    entry[0] += 1
                    entry[1] += bool(value)
                    entry[2] += success
    with (folder / "reliability.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["clock_min", "score_band", "q", "method", "all_trials",
                         "valid", "within_15pct", "success_fraction"])
        for group, (n, valid, hit) in sorted(counts.items()):
            writer.writerow([*group, n, valid, hit, hit / n])
    assert sum(v[0] for k, v in counts.items() if k[2:] == ("all", "amplitude")) == len(SPACINGS) * 2 * 2 * 3 * TRIALS
    print("10,752 held-out paired records. Each aggregate uses all trials in its stated stratum.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--summary-only", action="store_true", help="aggregate existing raw outcomes")
    args = parser.parse_args()
    if not args.summary_only:
        generate(args.directory)
    summarize(args.directory)

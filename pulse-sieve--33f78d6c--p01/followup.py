"""Paired post-review sensitivity analysis. Separate from the original seed matrix."""
import argparse
from collections import Counter
from math import comb
from pathlib import Path

import numpy as np

from pulse import classify, diagnose
from study import generated_trials, write_csv


def exact_pvalue(first, second):
    """Two-sided exact conditional binomial test of symmetric discordances."""
    n = first + second
    tail = sum(comb(n, k) for k in range(min(first, second) + 1))
    return min(1., 2 * tail / 2**n)


def run(out):
    out.mkdir(parents=True, exist_ok=True)
    result_rows, obs_rows, summary = [], [], []
    groups = {"original": range(1001, 1025), "review": range(5001, 5097), "additional": range(9001, 9129)}
    for group, seeds in groups.items():
        tables = {jitter: Counter() for jitter in (.03, .30)}
        for (seed, jitter, sigma, bias), truth, t, y in generated_trials(seeds):
            if jitter not in tables or sigma != .90 or bias != 5.:
                continue
            solutions = diagnose(t, y)
            result = []
            labels = []
            for method in ("floating_ls", "centered_fourier"):
                peak = solutions[method]
                label = classify(peak, truth, np.ptp(t))
                result.extend([peak["peak"], label])
                labels.append(label == "recovered")
            tables[jitter][tuple(labels)] += 1
            result_rows.append((group, seed, jitter, truth, *result))
            obs_rows.extend((group, seed, jitter, day, value) for day, value in zip(t, y))
        for jitter, table in tables.items():
            both, fitted, centered, neither = (table[k] for k in ((True, True), (True, False), (False, True), (False, False)))
            summary.append((group, len(seeds), jitter, both, fitted, centered, neither, fitted-centered,
                            exact_pvalue(fitted, centered)))
    write_csv(out / "paired_counts.csv", ("group", "n", "jitter", "both", "only_floating", "only_centered",
                                         "neither", "net_floating", "exact_p_two_sided"), summary)
    write_csv(out / "paired_trials.csv", ("group", "seed", "jitter", "truth", "floating_peak", "floating_class",
                                         "centered_peak", "centered_class"), result_rows)
    write_csv(out / "observations.csv", ("group", "seed", "jitter", "time_days", "value"), obs_rows)
    print(f"{len(obs_rows)} observations, {len(result_rows)} paired results, {len(summary)} tables")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    run(parser.parse_args().out)

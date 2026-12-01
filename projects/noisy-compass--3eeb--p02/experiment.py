"""Generate the registered matched trials and descriptive / confirmatory results."""
import argparse
import csv
import gzip
import io
import json
import math
from collections import defaultdict
from contextlib import contextmanager
from pathlib import Path
from statistics import mean, stdev

import numpy as np

from output import new_run
from compass import BUDGETS, MedianPolicy, hard_search, schedules

FIELDS = "mode,true_flip,budget,method,trial,truth,estimate,lower,upper,queries".split(",")
SIZE = 64


class Oracle:
    def __init__(self, truth, flips):
        self.truth = truth
        self.flips = flips
        self.queries = 0

    def ask(self, cut):
        if not 0 < cut < SIZE:
            raise ValueError("cut must leave both sides nonempty")
        answer = (self.truth < cut) ^ self.flips[self.queries]
        self.queries += 1
        return answer


@contextmanager
def zipped_csv(path):
    with path.open("wb") as stream:
        with gzip.GzipFile(filename="", mode="wb", fileobj=stream, mtime=0) as zipped:
            with io.TextIOWrapper(zipped, encoding="utf-8", newline="") as writer:
                yield writer


def observations(trials, seed):
    rng = np.random.Generator(np.random.PCG64(seed))
    truths = rng.integers(0, SIZE, size=trials)
    uniforms = rng.random((trials, max(BUDGETS)))
    for mode in ("iid", "block3"):
        source = uniforms if mode == "iid" else uniforms[:, :14].repeat(3, axis=1)
        for rate in (0.10, 0.25):
            flips = (source < rate).tolist()
            for trial, value in enumerate(truths.tolist()):
                prefix = (mode, rate)
                for name, odds in (("post10", 9), ("post25", 3)):
                    policy = MedianPolicy(SIZE, odds)
                    oracle = Oracle(value, flips[trial])
                    for step in range(1, max(BUDGETS) + 1):
                        cut = policy.query()
                        policy.observe(cut, oracle.ask(cut))
                        if step in BUDGETS:
                            yield (*prefix, step, name, trial, value, *policy.estimate(), oracle.queries)
                for budget in BUDGETS:
                    for name, repeats in schedules(budget).items():
                        oracle = Oracle(value, flips[trial])
                        estimate = hard_search(SIZE, repeats, oracle.ask)
                        yield (*prefix, budget, name, trial, value, estimate, None, None, oracle.queries)


def mean_interval(differences, z):
    center = mean(differences)
    half = z * stdev(differences) / math.sqrt(len(differences))
    return center, center - half, center + half


def wilson(flags):
    n = len(flags)
    p = mean(flags)
    z = 1.96
    denom = 1 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return p, center - half, center + half


def write_results(out, trials, seed):
    metrics = defaultdict(list)
    with zipped_csv(out / "trials.csv.gz") as file:
        writer = csv.writer(file)
        writer.writerow(FIELDS)
        for row in observations(trials, seed):
            mode, rate, budget, method, trial, truth, estimate, low, high, used = row
            assert used == budget
            writer.writerow(row)
            coverage = None if low is None else int(low <= truth <= high)
            width = None if low is None else high - low + 1
            group = metrics[mode, rate, budget, method]
            assert len(group) == trial
            group.append((abs(estimate - truth), coverage, width))

    with (out / "summary.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["mode", "true_flip", "budget", "method", "n", "mae", "exact",
                         "p95_abs_nearest_rank", "coverage", "width_in_cells"])
        for key, group in sorted(metrics.items()):
            errors, covered, widths = zip(*group)
            n = len(errors)
            writer.writerow([*key, n, mean(errors), errors.count(0) / n,
                             sorted(errors)[math.ceil(.95 * n) - 1],
                             None if covered[0] is None else mean(covered),
                             None if widths[0] is None else mean(widths)])

    def primary(method, mode="iid"):
        return metrics[mode, .25, 30, method]

    calibrated = primary("post25")
    effects = {}
    for method in ("uniform", "front"):
        paired = [a[0] - b[0] for a, b in zip(primary(method), calibrated)]
        effects[method] = mean_interval(paired, 2.242)
    h1 = "supported" if all(v[1] > 0 for v in effects.values()) else "inconclusive"
    if any(v[2] < 0 for v in effects.values()):
        h1 = "refuted"
    mismatch = [a[1] - b[1] for a, b in zip(calibrated, primary("post10"))]
    h2 = mean_interval(mismatch, 1.96)
    h3 = wilson([r[1] for r in primary("post25", "block3")])
    results = {"seed": seed, "trials_per_cell": trials,
               "interval_order": ["estimate", "lower", "upper"],
               "H1": {"paired_mae_improvement": effects, "outcome": h1},
               "H2": {"paired_coverage_difference": h2,
                      "outcome": "supported" if h2[1] >= .05 else "refuted" if h2[2] < .05 else "inconclusive"},
               "H3": {"block_coverage": h3,
                      "outcome": "supported" if h3[2] < .85 else "refuted" if h3[1] >= .85 else "inconclusive"}}
    (out / "hypotheses.json").write_text(json.dumps(results, indent=2) + "\n")
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("run"))
    parser.add_argument("--seed", type=int, default=41527)
    parser.add_argument("--trials", type=int, default=1024)
    args = parser.parse_args()
    if args.trials < 2 or args.seed < 0:
        parser.error("at least 2 trials and a nonnegative seed are required")
    try:
        with new_run(args.out) as prepared:
            write_results(prepared, args.trials, args.seed)
    except OSError as error:
        parser.exit(1, f'{error}\n')

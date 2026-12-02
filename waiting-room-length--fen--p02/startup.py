"""Post-registration study of an observation window starting exactly at a renewal."""
import argparse
import csv
import gzip
import io
from contextlib import ExitStack
from fractions import Fraction
from math import sqrt
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory

from experiment import csv_writer
from renewal import LAWS, WINDOWS, exact, inspect_path


def square_sum(n):
    return n * (n + 1) * (2 * n + 1) // 6


METRICS = ("full_wait", "recorded_wait", "censored")
MOMENTS = (*METRICS, "full_second", "recorded_second")


def ordinary_control(law, window):
    """Renewal-reward recurrence for expected cumulative rewards over ticks [0, h)."""
    if window < 1:
        raise ValueError("window must be positive")
    totals = [[Fraction(0)] * len(MOMENTS)]
    for h in range(1, window + 1):
        weighted = [Fraction(0)] * len(MOMENTS)
        for length, weight in zip(law.lengths, law.weights):
            m = min(length, h)
            initial = (m * (2 * length - m + 1) // 2, m * (m + 1) // 2,
                       m if length > h else 0, square_sum(length) - square_sum(length - m), square_sum(m))
            rest = totals[h - m]
            for i, prefix in enumerate(initial):
                weighted[i] += weight * (prefix + rest[i])
        totals.append([v / law.event_cdf[-1] for v in weighted])
    return {key: v / window for key, v in zip(MOMENTS, totals[-1])}


def stationary_control(law, window):
    control = exact(law, window)
    squares = 0
    for length, weight in zip(law.lengths, law.weights):
        for r in range(1, length + 1):
            k = min(window, r - 1)
            squares += weight * (square_sum(k) + (window - k) * r * r)
    return {
        **{key: control[key] for key in METRICS},
        "full_second": control["full_variance"] + control["full_wait"] ** 2,
        "recorded_second": Fraction(squares, law.time_cdf[-1] * window),
    }


def run(output, first_seed, seed_count, paths):
    if min(seed_count, paths) < 1:
        raise ValueError("seeds and paths must be positive")
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output) as directory:
        temp = Path(directory)
        with ExitStack() as stack:
            binary = stack.enter_context((temp / "startup_draws.csv.gz").open("wb"))
            compressed = stack.enter_context(gzip.GzipFile(filename="", mode="wb", fileobj=binary, mtime=0))
            raw = stack.enter_context(io.TextIOWrapper(compressed, encoding="utf-8", newline=""))
            writer = csv_writer(raw, ("law", "window", "initial", "seed", "path", "tick", "cycle_start",
                                      "inspected_gap", *METRICS))
            summary = stack.enter_context((temp / "startup.csv").open("w", newline="", encoding="utf-8"))
            sums_writer = csv_writer(summary, ("law", "window", "initial", "first_seed", "seeds", "paths_per_seed",
                                               "measure", "n", "exact_mean", "sample_mean", "analytic_se", "within_4se"))
            for law in LAWS:
                for window in WINDOWS:
                    for initial, solver in (("stationary", stationary_control), ("ordinary", ordinary_control)):
                        theory = solver(law, window)
                        totals = dict.fromkeys(METRICS, 0)
                        for seed in range(first_seed, first_seed + seed_count):
                            rng = Random(f"wr2/{law.name}/{window}/{initial}/{seed}")
                            for path in range(paths):
                                obs = inspect_path(law, window, rng, initial=initial)
                                del obs["ordinary_gap"]
                                writer.writerow(dict(law=law.name, window=window, initial=initial,
                                                     seed=seed, path=path, **obs))
                                for key in METRICS:
                                    totals[key] += obs[key]
                        n = seed_count * paths
                        for key in METRICS:
                            second = {"full_wait": "full_second", "recorded_wait": "recorded_second",
                                      "censored": "censored"}[key]
                            se = sqrt(float(theory[second] - theory[key] ** 2) / n)
                            truth, sample = float(theory[key]), totals[key] / n
                            sums_writer.writerow(dict(law=law.name, window=window, initial=initial,
                                                      first_seed=first_seed, seeds=seed_count, paths_per_seed=paths,
                                                      measure=key, n=n, exact_mean=truth, sample_mean=sample,
                                                      analytic_se=se, within_4se=abs(truth - sample) <= 4 * se))
        for filename in ("startup.csv", "startup_draws.csv.gz"):
            (temp / filename).replace(output / filename)
    return output / "startup.csv"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--first-seed", type=int, default=4000)
    parser.add_argument("--seeds", type=int, default=32)
    parser.add_argument("--paths", type=int, default=256)
    args = parser.parse_args()
    if min(args.seeds, args.paths) < 1:
        parser.error("--seeds and --paths must be positive")
    report = run(args.out, args.first_seed, args.seeds, args.paths)
    with report.open(encoding="utf-8", newline="") as f:
        records = list(csv.DictReader(f))
    for r in records:
        if r["initial"] == "ordinary" and r["measure"] == "recorded_wait":
            print(f'{r["law"]:12s} W={r["window"]:3s}  ordinary-start recorded wait'
                  f'  exact={float(r["exact_mean"]):.3f}  sampled={float(r["sample_mean"]):.3f}')
    passed = sum(r["within_4se"] == "True" for r in records)
    print(f"Within four analytic SEs: {passed}/{len(records)} measures")

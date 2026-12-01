"""Replay the full preregistered study and write deterministic evidence files."""
import argparse
import bisect
import csv
import gzip
import io
import json
import math
import random
from fractions import Fraction
from itertools import accumulate
from pathlib import Path

from cabinet import completion_curve, quantile, uniform_curve
from inclusion import all_seen

SCENARIOS = {"uniform": [4]*6, "mild": [5,4,4,4,4,3], "one": [1,3,4,4,4,4],
             "twins": [1,1,4,4,5,5], "spike": [1,3,3,3,3,27]}
SEEDS = [701, 1709, 3011]
TRIALS = 4096
HORIZON = 200
TARGETS = [Fraction(1, 2), Fraction(9, 10), Fraction(19, 20)]


def simulate(weights, seed):
    source = random.Random(seed)
    edges = list(accumulate(weights))
    full = (1 << len(weights)) - 1
    for _ in range(TRIALS):
        seen, draws = 0, 0
        while seen != full:
            card = bisect.bisect_right(edges, source.randrange(edges[-1]))
            seen |= 1 << card
            draws += 1
        yield draws


def save_csv(path, header, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def run(destination):
    destination.mkdir(parents=True, exist_ok=True)
    baseline = uniform_curve(6, HORIZON)
    base_q90 = quantile(baseline, TARGETS[1])
    pairs, outcomes, errors = [], [], []
    bound = math.sqrt(math.log(2 * len(SCENARIOS) * len(SEEDS) / .01) / (2 * TRIALS))
    summary = {}
    for label, weights in SCENARIOS.items():
        curve = completion_curve(weights, HORIZON)
        for draws, probability in enumerate(curve):
            if probability != all_seen(weights, draws):
                raise ArithmeticError(f"容斥与递推不符：{label}, t={draws}")
        q50, q90, q95 = [quantile(curve, q) for q in TARGETS]
        summary[label] = {"weights": weights, "q50": q50, "q90": q90, "q95": q95,
                          "gap_at_q90": q90 - base_q90 if q90 is not None else None,
                          "actual_at_uniform_q90": float(curve[base_q90])}
        for seed in SEEDS:
            times = list(simulate(weights, seed))
            outcomes.extend((label, seed, trial, t) for trial, t in enumerate(times, 1))
            times.sort()
            maximum = 0.0
            for t, p in enumerate(curve):
                successes = bisect.bisect_right(times, t)
                empirical = successes / TRIALS
                pairs.append((label, seed, t, str(p), str(baseline[t]), successes, TRIALS))
                maximum = max(maximum, abs(empirical - float(p)))
            errors.append((label, seed, maximum, 0, HORIZON))
    save_csv(destination / "paired.csv", ["scenario","seed","draws","weighted_cdf",
                                         "uniform_cdf","mc_complete","mc_trials"], pairs)
    with (destination / "trials.csv.gz").open("wb") as file:
        with gzip.GzipFile(filename="", fileobj=file, mode="wb", mtime=0) as zipped:
            with io.TextIOWrapper(zipped, encoding="utf-8", newline="") as stream:
                writer = csv.writer(stream, lineterminator="\n")
                writer.writerow(["scenario","seed","trial","completion_draw"])
                writer.writerows(outcomes)
    save_csv(destination / "errors.csv", ["scenario","seed","max_abs_cdf_error","window_start","window_end"], errors)
    q = {label: data["q90"] for label, data in summary.items()}
    judgments = {
        "H1": None if any(q[k] is None for k in ("one","twins","spike")) else
              all(2*q[k] >= 3*base_q90 for k in ("one","twins","spike")) and q["uniform"] == base_q90,
        "H2": None if q["twins"] is None or q["one"] is None else 5*q["twins"] >= 6*q["one"],
        "H3": all(row[2] <= bound for row in errors),
    }
    result = {"study": "CC6-01", "uniform_q90": base_q90, "scenarios": summary,
              "simultaneous_bound": bound, "max_observed": max(row[2] for row in errors),
              "cdf_window_inclusive": [0, HORIZON], "exact_oracle_points": len(SCENARIOS) * (HORIZON + 1),
              "seeds": SEEDS, "trials_per_group": TRIALS, "trials_file": "trials.csv.gz",
              "trials_beyond_window": sum(t > HORIZON for _, _, _, t in outcomes),
              "largest_completion_draw": max(t for _, _, _, t in outcomes),
              "trials": len(outcomes), "hypotheses_supported_in_scope": judgments}
    (destination / "summary.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    run(parser.parse_args().out)

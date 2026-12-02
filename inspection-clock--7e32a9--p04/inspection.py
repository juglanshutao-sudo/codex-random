"""Measure length-biased sampling and complete-window censoring."""
import argparse
import bisect
import json
import math
import random
import statistics
from dataclasses import dataclass, field
from pathlib import Path

MODELS = ("fixed", "binary", "exponential")
MEASURES = ("event", "clock", "complete")
BIN_UPPER_EDGES = (.5, 1, 2, 3, 4, 6, 8, 12, 16)


def interval(model, rng, clock=False):
    """Sample ordinary intervals, or sample the length-biased initial interval."""
    if model == "fixed":
        return 2.0
    if model == "binary":
        return 1.0 if rng.random() < (.25 if clock else .5) else 3.0
    draws = 2 if clock else 1
    return sum(2.0 * -math.log1p(-rng.random()) for _ in range(draws))


def trace(model, horizon, rng):
    """Observe a stationary window and choose one uniform clock probe inside it."""
    initial = interval(model, rng, clock=True)
    end = initial * (1 - rng.random())
    time = horizon * rng.random()
    picked = initial if time < end else None
    complete = []
    while end < horizon:
        length = interval(model, rng)
        remaining = horizon - end
        if length <= remaining:
            complete.append(length)
        start = end
        end += length
        if picked is None and start <= time < end:
            picked = length
    if picked is None:
        raise RuntimeError("clock probe was outside the simulated intervals")
    return picked, complete


def _exponential_complete(horizon):
    # Scale to x in [0,1]. The weight is (1-x) exp(-horizon*x/2).
    s = horizon / 2
    if s <= .5:
        factor = 1.0
        denominator = numerator = 0.0
        for k in range(20):
            denominator += factor / ((k + 1) * (k + 2))
            numerator += factor / ((k + 2) * (k + 3))
            factor *= -s / (k + 1)
        return horizon * numerator / denominator
    correction = math.exp(-s)
    return 2 * ((s - 2) + (s + 2) * correction) / (s - 1 + correction)


def targets(model, horizon):
    """Return event mean, equilibrium clock mean, and pooled complete-window mean."""
    if model == "fixed":
        return (2, 2, 2 if horizon > 2 else None)
    if model == "binary":
        weights = [max(horizon - length, 0) for length in (1, 3)]
        complete = (weights[0] + 3 * weights[1]) / sum(weights) if any(weights) else None
        return (2, 2.5, complete)
    return (2, 4, _exponential_complete(horizon))


@dataclass
class Tally:
    count: int = 0
    total: float = 0
    bins: list = field(default_factory=lambda: [0] * (len(BIN_UPPER_EDGES) + 1))

    def add(self, value):
        self.count += 1
        self.total += value
        self.bins[bisect.bisect_right(BIN_UPPER_EDGES, value)] += 1

    def record(self):
        return {"count": self.count, "sum": self.total, "bins": self.bins}


def summarize(batches):
    count = sum(row["count"] for row in batches)
    total = math.fsum(row["sum"] for row in batches)
    mean = total / count if count else None
    # Delta-method cluster standard error for a ratio of pooled counts.
    se = None
    if count and len(batches) > 1:
        residuals = [row["sum"] - mean * row["count"] for row in batches]
        se = statistics.stdev(residuals) * math.sqrt(len(batches)) / count
    return {
        "count": count, "sum": total, "mean": mean, "cluster_se": se,
        "bins": [sum(items) for items in zip(*(row["bins"] for row in batches))],
    }


def run(models, windows, trajectories, replicates, seed):
    if not models or any(model not in MODELS for model in models):
        raise ValueError("choose one or more supported distributions")
    if not windows or any(not math.isfinite(w) or not 0 < w <= 1000 for w in windows):
        raise ValueError("windows must be finite and in (0, 1000]")
    if trajectories < 1 or replicates < 2:
        raise ValueError("require at least one trajectory and two replicates")
    master = random.Random(seed)
    cases = []
    for model in models:
        for horizon in windows:
            batches = []
            for _ in range(replicates):
                sub_seed = master.getrandbits(64)
                rng = random.Random(sub_seed)
                tallies = {name: Tally() for name in MEASURES}
                for _ in range(trajectories):
                    tallies["event"].add(interval(model, rng))
                    picked, complete = trace(model, horizon, rng)
                    tallies["clock"].add(picked)
                    for length in complete:
                        tallies["complete"].add(length)
                batches.append({"seed": sub_seed, **{
                    name: tally.record() for name, tally in tallies.items()
                }})
            cases.append({
                "distribution": model, "window": horizon, "replicates": batches,
                "targets": dict(zip(MEASURES, targets(model, horizon))),
                "estimates": {name: summarize([batch[name] for batch in batches])
                              for name in MEASURES},
            })
    return {
        "seed": seed, "trajectories_per_replicate": trajectories,
        "bin_upper_edges_exclusive": BIN_UPPER_EDGES, "cases": cases,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--distribution", choices=MODELS, action="append",
                        help="repeat for multiple models; default: all")
    parser.add_argument("--window", type=float, action="append",
                        help="repeat for multiple widths; default: 2 and 8")
    parser.add_argument("--replicates", type=int, default=24)
    parser.add_argument("--trajectories", type=int, default=2000)
    parser.add_argument("--seed", type=int, default=73421)
    parser.add_argument("--output", type=Path, help="write counts, bins, and seeds as JSON")
    args = parser.parse_args()
    try:
        result = run(args.distribution or MODELS, args.window or (2, 8),
                     args.trajectories, args.replicates, args.seed)
        if args.output is not None:
            args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n",
                                   encoding="utf-8")
    except (ValueError, OSError) as error:
        parser.error(str(error))
    print("distribution    window  sample     count     mean   target       SE")
    for case in result["cases"]:
        for name, estimate in case["estimates"].items():
            values = [estimate["mean"], case["targets"][name], estimate["cluster_se"]]
            formatted = " ".join(f"{v:8.4f}" if v is not None else "       —" for v in values)
            print(f"{case['distribution']:14} {case['window']:7g}  {name:8} "
                  f"{estimate['count']:8d} {formatted}")


if __name__ == "__main__":
    main()

"""Test inverse-coverage weighting near the observable-support boundary."""
import argparse
import json
import math
import random
import statistics
from pathlib import Path

from inspection import targets, trace

SUPPORT = (1, 3)


def weighted_mean(weights):
    total = sum(weights)
    return sum(length * weight for length, weight in zip(SUPPORT, weights)) / total if total else None


def estimates(horizon, counts):
    raw = weighted_mean(counts)
    inverse = [count / (horizon - length) if horizon > length else 0
               for length, count in zip(SUPPORT, counts)]
    visible = weighted_mean(inverse)
    return raw, visible, visible if horizon > max(SUPPORT) else None


def simulate(windows, batches, trajectories, seed):
    if batches < 2 or trajectories < 1:
        raise ValueError("require at least two batches and one trajectory per batch")
    if not windows or any(not math.isfinite(w) or not 0 < w <= 1000 for w in windows):
        raise ValueError("windows must be finite and in (0, 1000]")
    master = random.Random(seed)
    cases = []
    for horizon in windows:
        rows = []
        for _ in range(batches):
            sub_seed = master.getrandbits(64)
            rng = random.Random(sub_seed)
            counts = [0, 0]
            for _ in range(trajectories):
                _, complete = trace("binary", horizon, rng)
                for length in complete:
                    counts[int(length == 3)] += 1
            raw, visible, corrected = estimates(horizon, counts)
            rows.append({
                "seed": sub_seed, "complete_counts": counts, "raw_mean": raw,
                "corrected_visible_mean": visible, "corrected_full_mean": corrected,
            })
        counts = [sum(column) for column in zip(*(row["complete_counts"] for row in rows))]
        raw, visible, corrected = estimates(horizon, counts)
        full_batch_means = [r["corrected_full_mean"] for r in rows if r["corrected_full_mean"] is not None]
        cases.append({
            "window": horizon, "complete_counts": counts, "raw_mean": raw,
            "raw_target": targets("binary", horizon)[2], "ordinary_target": 2,
            "corrected_visible_mean": visible, "corrected_full_mean": corrected,
            "zero_long_batches": sum(r["complete_counts"][1] == 0 for r in rows),
            "expected_long_count_per_batch": trajectories * max(horizon - 3, 0) / 4,
            "corrected_batch_min_median_max": (
                [min(full_batch_means), statistics.median(full_batch_means), max(full_batch_means)]
                if full_batch_means else None
            ),
            "batches": rows,
        })
    return {"seed": seed, "trajectories_per_batch": trajectories, "support": SUPPORT, "cases": cases}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--window", type=float, action="append")
    parser.add_argument("--batches", type=int, default=32)
    parser.add_argument("--trajectories", type=int, default=2500)
    parser.add_argument("--seed", type=int, default=29381)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        result = simulate(args.window or (2, 3, 3.001, 3.01, 4, 8),
                          args.batches, args.trajectories, args.seed)
        if args.output:
            args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    except (ValueError, OSError) as error:
        parser.error(str(error))
    print("window    short    long    raw      visible  full     zero-long batches")
    for case in result["cases"]:
        short, long = case["complete_counts"]
        means = [case[key] for key in ("raw_mean", "corrected_visible_mean", "corrected_full_mean")]
        display = "  ".join(f"{value:7.4f}" if value is not None else "      —" for value in means)
        print(f"{case['window']:6g}  {short:7d} {long:7d}  {display}  "
              f"{case['zero_long_batches']:>3}/{len(case['batches'])}")


if __name__ == "__main__":
    main()

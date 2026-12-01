"""Reproduce the seed-level experiment and pointwise paired bootstrap intervals."""
import argparse
import collections
from pathlib import Path
from random import Random
from statistics import mean
from queue_glass import CONDITIONS, MEASURES, SIGNALS, metrics, schedule, workload, write_rows


def run_grid(seeds, signals, n):
    records = []
    for condition in CONDITIONS:
        for seed in seeds:
            first = workload(seed, condition, 1, n)
            controls = {p: metrics(schedule(first, p)) for p in ("fcfs", "oracle")}
            for p, measured in controls.items():
                records.append(dict(condition=condition, seed=seed, jobs=n, signal="", policy=p, **measured))
            for signal in signals:
                jobs = workload(seed, condition, signal, n)
                measured = metrics(schedule(jobs, "predicted"))
                if signal == 1 and measured != controls["oracle"]:
                    raise RuntimeError("perfect predictions must reproduce oracle metrics")
                records.append(dict(condition=condition, seed=seed, jobs=n, signal=signal,
                                    policy="predicted", **measured))
    return records


def summarize(records):
    baselines = {(r["condition"], r["seed"]): r for r in records if r["policy"] == "fcfs"}
    groups = collections.defaultdict(list)
    for r in records:
        if r["policy"] != "fcfs":
            groups[r["condition"], r["policy"], r["signal"]].append(r)
    summary = []
    for (condition, policy, signal), group in groups.items():
        for measure in MEASURES:
            data = [(g[measure], baselines[condition, g["seed"]][measure]) for g in group]
            pairs = [(a, b) for a, b in data if a is not None and b is not None]
            if not pairs:
                continue
            deltas = [a - b for a, b in pairs]
            rng = Random(61084)
            bootstrap = sorted(sum(rng.choices(deltas, k=len(deltas))) / len(deltas)
                               for _ in range(2000))
            # Nearest-rank 2.5th and 97.5th percentiles of 2,000 resamples.
            summary.append(dict(condition=condition, policy=policy, signal=signal,
                                measure=measure, paired_seeds=len(pairs),
                                policy_mean=mean(a for a, _ in pairs), fcfs_mean=mean(b for _, b in pairs),
                                delta=mean(deltas), ci_lo=bootstrap[49], ci_hi=bootstrap[1949]))
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("evidence"))
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    records = run_grid(range(40), SIGNALS, 400)
    results = summarize(records)
    write_rows(args.output / "seeds.csv", records)
    write_rows(args.output / "paired.csv", results)
    print(f"{len(records)} seed-policy rows, {len(results)} summaries.")


if __name__ == "__main__":
    main()

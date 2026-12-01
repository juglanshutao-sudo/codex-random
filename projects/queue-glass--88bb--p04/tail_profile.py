"""Conditional empirical waiting-time survival for the upper service-size decile."""
import argparse
from pathlib import Path
from statistics import mean
from queue_glass import CONDITIONS, LONG_SIZE, POLICIES, schedule, workload, write_rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("evidence"))
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    counts = []
    for condition in CONDITIONS:
        for seed in range(40):
            jobs = workload(seed, condition, 0.5)
            for policy in POLICIES:
                waits = [e.start - e.job.arrival for e in schedule(jobs, policy) if e.job.size >= LONG_SIZE]
                for limit in (5, 10, 20, 40, 80, 160):
                    counts.append(dict(condition=condition, seed=seed, policy=policy, limit=limit,
                                       delayed=sum(w >= limit for w in waits), count=len(waits)))
    write_rows(args.output / "tail-counts.csv", counts)
    summary = []
    for condition in CONDITIONS:
        for limit in (5, 10, 20, 40, 80, 160):
            row = {"condition": condition, "limit": limit}
            for policy in POLICIES:
                selected = [r for r in counts if r["condition"] == condition and r["limit"] == limit
                            and r["policy"] == policy and r["count"]]
                row[policy] = mean(r["delayed"] / r["count"] for r in selected)
            summary.append(row)
    write_rows(args.output / "tail-profile.csv", summary)


if __name__ == "__main__":
    main()

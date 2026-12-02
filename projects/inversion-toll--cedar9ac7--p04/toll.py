"""Exact weighted-completion loss for simultaneous single-machine batches."""
import argparse
import csv
import json
import sys
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path


@dataclass(frozen=True)
class Job:
    id: str
    actual: int
    estimate: int
    weight: int


def read_tape(stream):
    reader = csv.DictReader(stream, strict=True)
    if reader.fieldnames != ["id", "actual", "estimate", "weight"]:
        raise ValueError("expected CSV header id,actual,estimate,weight")
    jobs = []
    ids = set()
    for row in reader:
        name = (row["id"] or "").strip()
        if not name or name in ids or None in row:
            raise ValueError(f"line {reader.line_num}: missing or repeated id, or extra field")
        try:
            values = [int(row[key]) for key in ("actual", "estimate", "weight")]
        except (ValueError, TypeError):
            raise ValueError(f"line {reader.line_num}: expected three positive integers") from None
        if min(values) < 1:
            raise ValueError(f"line {reader.line_num}: all numeric values must be positive")
        jobs.append(Job(name, *values))
        ids.add(name)
    if not jobs:
        raise ValueError("a batch must contain at least one job")
    return jobs


def order(jobs, policy):
    if policy == "input":
        return list(jobs)
    field = {"oracle": "actual", "predicted": "estimate"}[policy]
    return sorted(jobs, key=lambda job: Fraction(getattr(job, field), job.weight))


def weighted_completion(jobs):
    time = cost = 0
    for job in jobs:
        time += job.actual
        cost += time * job.weight
    return cost


def pair_ledger(jobs, limit=5):
    """Enumerate erroneous pairs; limits apply only to the stored examples."""
    total = count = 0
    witnesses = []
    for j, later in enumerate(jobs):
        for i in range(j):
            earlier = jobs[i]
            cost = earlier.actual * later.weight - later.actual * earlier.weight
            if cost > 0:
                count += 1
                total += cost
                if len(witnesses) < limit:
                    witnesses.append({"earlier": earlier.id, "later": later.id, "charge": cost})
    return total, count, witnesses


def certificate(jobs, policy, limit):
    schedule = order(jobs, policy)
    optimal = order(jobs, "oracle")
    oracle = weighted_completion(optimal)
    actual = weighted_completion(schedule)
    toll, count, witnesses = pair_ledger(schedule, limit)
    if actual - oracle != toll:
        raise ArithmeticError("pair charges do not reconcile")
    timeline = []
    time = 0
    for job in schedule:
        timeline.append(dict(id=job.id, start=time, end=time+job.actual, weight=job.weight,
                             actual=job.actual, estimate=job.estimate))
        time += job.actual
    return dict(policy=policy, weighted_completion=actual, optimal_completion=oracle,
                regret=toll, strict_inversions=count, witnesses=witnesses,
                omitted_witnesses=count-len(witnesses), oracle_order=[j.id for j in optimal],
                schedule=timeline)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("tape", type=Path, help="CSV batch; see examples/press.csv")
    p.add_argument("--policy", choices=["predicted", "input", "oracle"], default="predicted")
    p.add_argument("--witnesses", type=int, default=8, help="include at most this many pair rows")
    args = p.parse_args(argv)
    if args.witnesses < 0:
        p.error("--witnesses must be nonnegative")
    try:
        with args.tape.open(encoding="utf-8-sig", newline="") as stream:
            data = certificate(read_tape(stream), args.policy, args.witnesses)
        print(json.dumps(data, indent=2, ensure_ascii=False))
    except (OSError, UnicodeError, csv.Error, ValueError) as exc:
        p.exit(2, f"batch error: {exc}\n")


if __name__ == "__main__":
    main()

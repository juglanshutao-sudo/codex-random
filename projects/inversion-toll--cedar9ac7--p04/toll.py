"""Exact weighted-completion loss for simultaneous single-machine batches."""
import argparse
import csv
import json
import sys
from bisect import bisect_left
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


class PrefixLedger:
    """Counts, service and weights of previous jobs at each true ratio rank."""
    def __init__(self, levels):
        self.tree = [[0, 0, 0] for _ in range(levels + 1)]

    def add(self, rank, job):
        while rank < len(self.tree):
            entry = self.tree[rank]
            entry[0] += 1
            entry[1] += job.actual
            entry[2] += job.weight
            rank += rank & -rank

    def through(self, rank):
        count = service = weight = 0
        while rank:
            c, p, w = self.tree[rank]
            count += c
            service += p
            weight += w
            rank -= rank & -rank
        return count, service, weight

    def locate(self, index):
        """Find rank and within-rank offset of the zero-based cumulative count."""
        rank = 0
        step = 1 << (len(self.tree).bit_length() - 1)
        while step:
            trial = rank + step
            if trial < len(self.tree) and self.tree[trial][0] <= index:
                index -= self.tree[trial][0]
                rank = trial
            step >>= 1
        return rank + 1, index


def audit(schedule, limit):
    ratios = [Fraction(j.actual, j.weight) for j in schedule]
    levels = {q: i for i, q in enumerate(sorted(set(ratios)), 1)}
    ledger = PrefixLedger(len(levels))
    bins = [[] for _ in range(len(levels) + 1)]
    service = weight = 0
    charges = []
    inversions = 0
    witnesses = []
    for i, (job, ratio) in enumerate(zip(schedule, ratios)):
        rank = levels[ratio]
        count_le, service_le, weight_le = ledger.through(rank)
        higher_count = i - count_le
        charges.append((service-service_le)*job.weight - (weight-weight_le)*job.actual)
        inversions += higher_count
        # Prefix select visits just the requested witnesses. Equal ratios are skipped.
        for index in range(count_le, count_le + min(higher_count, limit-len(witnesses))):
            found, within = ledger.locate(index)
            earlier = bins[found][within]
            witnesses.append({"earlier": earlier.id, "later": job.id,
                              "charge": earlier.actual*job.weight - job.actual*earlier.weight})
        bins[rank].append(job)
        ledger.add(rank, job)
        service += job.actual
        weight += job.weight
    return charges, inversions, witnesses


def certificate(jobs, policy, limit):
    schedule = order(jobs, policy)
    optimal = order(jobs, "oracle")
    oracle = weighted_completion(optimal)
    actual = weighted_completion(schedule)
    by_job, count, witnesses = audit(schedule, limit)
    toll = sum(by_job)
    if actual - oracle != toll:
        raise ArithmeticError("pair charges do not reconcile")
    timeline = []
    time = 0
    for job, charge in zip(schedule, by_job):
        timeline.append(dict(id=job.id, start=time, end=time+job.actual, weight=job.weight,
                             actual=job.actual, estimate=job.estimate, avoidable_cost=charge))
        time += job.actual
    return dict(policy=policy, weighted_completion=actual, optimal_completion=oracle,
                regret=toll, strict_inversions=count, witnesses=witnesses,
                omitted_witnesses=count-len(witnesses), oracle_order=[j.id for j in optimal],
                schedule=timeline)


def isolated_repairs(jobs):
    """Price each possible one-job correction while keeping all other forecasts fixed."""
    original_index = {job.id: i for i, job in enumerate(jobs)}
    ranked = order(jobs, "predicted")
    keys = [(Fraction(j.estimate, j.weight), original_index[j.id]) for j in ranked]
    service = [0]
    weight = [0]
    for j in ranked:
        service.append(service[-1] + j.actual)
        weight.append(weight[-1] + j.weight)

    repairs = []
    for old, job in enumerate(ranked):
        key = Fraction(job.actual, job.weight), original_index[job.id]
        insert = bisect_left(keys, key)
        if insert > old:
            # Move later over the jobs between this job and the insertion boundary.
            lo, hi = old + 1, insert
            new = insert - 1
            sign = 1
        else:
            lo, hi = insert, old
            new = insert
            sign = -1
        delta = sign * ((service[hi]-service[lo])*job.weight
                        - (weight[hi]-weight[lo])*job.actual)
        repairs.append(dict(id=job.id, old_index=old, new_index=new, cost_change=delta))
    return repairs


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("tape", type=Path, help="CSV batch; see examples/press.csv")
    p.add_argument("--policy", choices=["predicted", "input", "oracle"], default="predicted")
    p.add_argument("--witnesses", type=int, default=8, help="include at most this many pair rows")
    p.add_argument("--repairs", action="store_true",
                   help="also price each forecast correction separately (predicted policy only)")
    args = p.parse_args(argv)
    if args.repairs and args.policy != "predicted":
        p.error("--repairs evaluates the predicted policy")
    if args.witnesses < 0:
        p.error("--witnesses must be nonnegative")
    try:
        with args.tape.open(encoding="utf-8-sig", newline="") as stream:
            jobs = read_tape(stream)
        data = certificate(jobs, args.policy, args.witnesses)
        if args.repairs:
            data["single_forecast_corrections"] = isolated_repairs(jobs)
        print(json.dumps(data, indent=2, ensure_ascii=False))
    except (OSError, UnicodeError, csv.Error, ValueError) as exc:
        p.exit(2, f"batch error: {exc}\n")


if __name__ == "__main__":
    main()

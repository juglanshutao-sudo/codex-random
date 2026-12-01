"""Compare a full-trace rebuild with the immutable primary endpoints."""
import argparse
from collections import Counter
import csv
import gzip
import hashlib
import json
import math
from pathlib import Path

CLOCK_FIELDS = {"solver_seconds", "observed_wall_seconds", "diagnostic_seconds", "final_score_seconds"}


def key(row):
    return tuple(row[k] for k in ("grid", "spread", "seed", "arm"))


def audit(original, observed):
    with (original / "runs.csv").open() as f:
        primary = {key(r):r for r in csv.DictReader(f)}
    with (observed / "runs.csv").open() as f:
        fresh = {key(r):r for r in csv.DictReader(f)}
    if primary.keys() != fresh.keys():
        raise ValueError("primary and observed run identifiers differ")
    for group, row in primary.items():
        if any(fresh[group][k] != row[k] for k in row if k not in CLOCK_FIELDS):
            raise ValueError(f"endpoint changed for {group}")
    next_product, events, last = Counter(), Counter(), {}
    archive = observed / "traces.csv.gz"
    with gzip.open(archive, "rt") as f:
        for step in csv.DictReader(f):
            group = key(step)
            number = int(step["products"])
            if group not in primary or number != next_product[group]:
                raise ValueError(f"unexpected product {number} for {group}")
            if (number == 0) != (step["event"] == "start"):
                raise ValueError(f"invalid initial event for {group}")
            next_product[group] += 1
            events[step["event"]] += 1
            last[group] = step
    for group, row in primary.items():
        if next_product[group] != int(row["products"]) + 1:
            raise ValueError(f"incomplete trace for {group}")
        for k in ("recursive_rel", "true_rel"):
            if not math.isclose(float(last[group][k]), float(row[k]), rel_tol=5e-9, abs_tol=1e-30):
                raise ValueError(f"last trace {k} differs for {group}")
    if (original / "strata.csv").read_bytes() != (observed / "strata.csv").read_bytes():
        raise ValueError("stratified results differ")
    scoring = [float(r["final_score_seconds"]) for r in fresh.values()]
    if not all(t >= 0 for t in scoring):
        raise ValueError("invalid scoring time")
    return dict(matched_nontiming_endpoints=len(primary), tracked_trajectories=len(last),
                trace_records=sum(events.values()), events=events, identical_strata=True,
                compressed_trace_sha256=hashlib.sha256(archive.read_bytes()).hexdigest(),
                scoring_calls=len(scoring), aggregate_final_score_seconds=sum(scoring),
                final_score_seconds_range=[min(scoring),max(scoring)])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("complete_run", type=Path)
    args = parser.parse_args()
    print(json.dumps(audit(Path(__file__).parent / "evidence", args.complete_run), indent=2))

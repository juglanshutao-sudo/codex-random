"""Post-registration sensitivity: reuse published primary passengers, audit rides and vary dwell."""
import argparse
import csv
import gzip
import json
from collections import defaultdict
from itertools import groupby
from pathlib import Path
from statistics import mean

from lift import Rider, metrics, replay
from study import HORIZON, POLICIES, TRACE_FIELDS, ci, save_rows

ROOT = Path(__file__).resolve().parent


def audit(trace, run, capacity):
    # Independent identities for a non-reversing occupied car.
    assert set(run.rides) == {p.id for p in trace}
    assert run.seat_floors == sum(abs(p.destination - p.origin) for p in trace)
    transitions = []
    for p in trace:
        board, exit_time = run.rides[p.id]
        assert p.arrival_ms <= board < exit_time
        assert exit_time - board >= 3000 * abs(p.destination - p.origin)
        transitions.extend(((board, 1), (exit_time, -1)))
    load = peak = 0
    for _, events in groupby(sorted(transitions), key=lambda item: item[0]):
        # Departed riders release their seats before new riders take them.
        for _, delta in events:
            load += delta
            assert 0 <= load <= capacity
            peak = max(peak, load)
    assert load == 0 and peak == run.peak_load


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    traces = defaultdict(list)
    with gzip.open(ROOT/"evidence/baseline/traces.csv.gz", "rt", newline="") as data:
        for row in csv.DictReader(data):
            if row["profile"] == "balanced" and row["rate_per_min"] == "6":
                traces[int(row["seed"])].append(Rider(*(int(row[k]) for k in TRACE_FIELDS)))
    assert sorted(traces) == list(range(100, 124))
    records, groups = [], []
    for dwell, admit in [(2000, False), (4000, False), (8000, False), (4000, True)]:
        pairs = []
        for seed, trace in sorted(traces.items()):
            p95 = []
            for policy in POLICIES:
                run = replay(trace, policy, capacity=6, dwell_ms=dwell, admit_at_close=admit)
                audit(trace, run, 6)
                row = metrics(trace, run, 6, HORIZON)
                p95.append(row["p95_wait_s"])
                records.append((dwell, admit, seed, policy, row["passengers"], row["p95_wait_s"],
                                row["waiting_at_cutoff"], row["stops"], row["last_exit_s"]))
            pairs.append(p95)
        deltas = [a-b for a,b in pairs]
        groups.append(dict(dwell_ms=dwell, admit_at_close=admit,
                           nearest_p95_s=mean(a for a,b in pairs), sweep_p95_s=mean(b for a,b in pairs),
                           delta_s=mean(deltas), ci95_s=ci(deltas)))
    save_rows(args.out/"replicates.csv", ("dwell_ms", "admit_at_close", "seed", "policy",
              "passengers", "p95_wait_s", "waiting_at_cutoff", "stops", "last_exit_s"), records)
    (args.out/"groups.json").write_text(json.dumps(groups, indent=2) + "\n")
    print(f"Audited {len(records)} runs, {sum(r[4] for r in records)} passenger journeys")


if __name__ == "__main__":
    main()

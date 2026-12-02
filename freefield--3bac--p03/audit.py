"""Verify every committed seeded event and per-trace count against a cell oracle."""
import argparse
import csv
import gzip
from itertools import groupby, zip_longest
from pathlib import Path

from cell_oracle import oracle
from freefield import FAMILIES, POLICIES, Request, replay


def read_pairs(panel):
    with (panel / "pairs.csv").open(newline="") as source:
        rows = list(csv.DictReader(source))
    pairs = {(r["family"], int(r["seed"]), int(r["arena"])): r for r in rows}
    expected = {(f, s, c) for f in FAMILIES for s in range(64) for c in (64, 96, 128)}
    if len(rows) != len(expected) or set(pairs) != expected:
        raise ValueError("missing or duplicate fixed-panel run")
    return pairs


def audit(panel):
    pairs = read_pairs(panel)
    count = 0
    with gzip.open(panel / "traces.csv.gz", "rt", newline="") as stream:
        rows = csv.DictReader(stream)
        for (family, seed), group in groupby(rows, lambda r: (r["family"], int(r["seed"]))):
            trace = [Request(r["id"], int(r["arrival"]), int(r["departure"]), int(r["size"]))
                     for r in group]
            if len(trace) != 320 or len({r.id for r in trace}) != 320:
                raise ValueError(f"unexpected trace length or duplicate ID in {family}/{seed}")
            for capacity in (64, 96, 128):
                pair = pairs.pop((family, seed, capacity))
                if int(pair["offered"]) != len(trace):
                    raise ValueError("incorrect offered count")
                fragment_counts = []
                for policy in POLICIES:
                    counters = dict(fragmentation=0, capacity=0, accepted_units=0)
                    actual = replay(trace, capacity, policy)
                    expected = oracle(trace, capacity, policy)
                    for event, reference in zip_longest(actual, expected):
                        if event != reference:
                            raise ValueError(f"{family}/{seed}/{capacity}/{policy}: {event} != {reference}")
                        count += 1
                        status = reference[4]
                        if status in ("fragmentation", "capacity"):
                            counters[status] += 1
                        elif status == "placed":
                            counters["accepted_units"] += reference[3]
                    counters["rejected"] = counters["fragmentation"] + counters["capacity"]
                    for metric, value in counters.items():
                        if value != int(pair[f"{policy}_{metric}"]):
                            raise ValueError(f"{family}/{seed}/{capacity}/{policy}: bad {metric}")
                    fragment_counts.append(counters["fragmentation"])
                delta = 1000 * (fragment_counts[1] - fragment_counts[0]) / len(trace)
                if delta != float(pair["delta_per_1000"]):
                    raise ValueError("paired contrast disagrees")
    if pairs:
        raise ValueError("some panel traces were missing")
    return count


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("panel", type=Path)
    n = audit(parser.parse_args().panel)
    print(f"{n} event tuples and 384 paired raw records agree with occupied-cell replay")

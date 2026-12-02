"""Compare totals across repeated scans under ordinary and colliding hot identifiers."""
import argparse
import csv
from pathlib import Path
from cachelab import make_trace, replay, slot_for

SEEDS = (7, 23, 59, 101)


def renamed(trace, collide):
    hot_keys = list(range(32))
    if collide:
        hot_keys = []
        key = 10_000_000
        while len(hot_keys) < 32:
            if slot_for(key, 64) == 0:
                hot_keys.append(key)
            key += 1
    return [(phase, hot_keys[key] if key < 32 else key)
            for phase, key in trace] if collide else trace


def measure():
    for seed in SEEDS:
        first = make_trace("scan", seed, 64, 192)
        for cycles in (1, 2, 4, 8):
            trace = list(first)
            for epoch in range(1, cycles):
                # The next scan consists of unseen cold objects, preserving hot identities.
                for phase, key in first:
                    if phase != "warm":
                        trace.append((phase, key + 192 * epoch if phase == "scan" else key))
            for collide in (False, True):
                events = renamed(trace, collide)
                _, paired = replay(events, seed, "sensitivity", 192, 8192, 128, 64)
                hits = {policy: sum(r[policy+"_hits"] for r in paired)
                        for policy in ("lru", "matched_lru", "gate")}
                recovery = next(r for r in paired if r["phase"] == "recovery")
                yield dict(seed=seed, cycles=cycles, key_mapping="same_slot" if collide else "original",
                           requests=len(events), **hits,
                           whole_delta_pp=round(100*(hits["gate"]-hits["lru"])/len(events),6),
                           recovery_requests=recovery["requests"], recovery_lru=recovery["lru_hits"],
                           recovery_gate=recovery["gate_hits"])


def write(path):
    rows = list(measure())
    with path.open("w", newline="") as target:
        writer = csv.DictWriter(target, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    rows = write(parser.parse_args().out)
    for row in rows:
        print(row["seed"], row["cycles"], row["key_mapping"], row["whole_delta_pp"])

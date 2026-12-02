"""Generate all preregistered traces, paired observations and a finite census."""
import argparse
import csv
import itertools
import json
import random
from collections import Counter
from pathlib import Path
from statistics import median

from disk import POLICIES, metrics, simulate

KINDS = ("dense", "hot", "loose")


def workload(kind, seed):
    rng = random.Random(seed)
    if kind == "hot":
        rows = [(0, 32), (0, 0)]
        while len(rows) < 96:
            rows.append((rows[-1][0] + rng.randint(1, 3), 32))
        return rows
    gap = (0, 4) if kind == "dense" else (12, 48)
    rows, time = [], 0
    for i in range(96):
        if i:
            time += rng.randint(*gap)
        rows.append((time, rng.randrange(64)))
    return rows


def enumerate_small():
    counts = Counter()
    examples = {}
    for n in range(1, 5):
        for times in itertools.combinations_with_replacement((0, 1, 4), n):
            for tracks in itertools.product((31, 32, 33), repeat=n):
                trace = list(zip(times, tracks))
                scores = {p: metrics(simulate(trace, p)) for p in ("look", "frozen")}
                change = scores["frozen"]["max_wait"] - scores["look"]["max_wait"]
                label = "frozen_lower" if change < 0 else "frozen_higher" if change > 0 else "equal"
                counts[label] += 1
                if label not in examples:
                    examples[label] = dict(trace=trace, policies=scores)
    return dict(counts=dict(counts), first_examples=examples)


def csv_out(path, fields, rows):
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def run(out):
    out.mkdir(exist_ok=True, parents=True)
    inputs, samples, summaries = [], [], []
    for kind in KINDS:
        for seed in range(32):
            trace = workload(kind, seed)
            for i, (arrival, track) in enumerate(trace):
                inputs.append(dict(kind=kind, seed=seed, id=i, arrival=arrival, track=track))
            for transfer in (1, 2, 4):
                for policy in POLICIES:
                    events = simulate(trace, policy, transfer)
                    tagged = next(e.wait for e in events if e.id == 1) if kind == "hot" else ""
                    samples.append(dict(kind=kind, seed=seed, transfer=transfer, policy=policy,
                                        **metrics(events), tagged_wait=tagged))
    lookup = {(s["kind"], s["transfer"], s["seed"], s["policy"]): s for s in samples}
    for kind, transfer in itertools.product(KINDS, (1, 2, 4)):
        for a, b, metric in [("look", "fcfs", "seek"), ("frozen", "look", "max_wait"),
                             ("frozen", "look", "seek")]:
            diffs = [lookup[kind, transfer, seed, a][metric] - lookup[kind, transfer, seed, b][metric]
                     for seed in range(32)]
            summaries.append(dict(kind=kind, transfer=transfer, comparison=f"{a}-{b}", metric=metric,
                                  lower=sum(x < 0 for x in diffs), equal=diffs.count(0),
                                  higher=sum(x > 0 for x in diffs), median_difference=median(diffs)))
    for name, rows in [("inputs", inputs), ("samples", samples), ("comparisons", summaries)]:
        csv_out(out / f"{name}.csv", list(rows[0]), rows)
    (out / "census.json").write_text(json.dumps(enumerate_small(), indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    run(parser.parse_args().output)

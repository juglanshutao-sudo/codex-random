"""Paired trials on a frozen finite collection of three arrival families."""
import csv
import json
from pathlib import Path
from random import Random
from math import ceil
from statistics import mean, median
from analysis import write_analysis
from packing import certificate, lower_bound, placements, verify

FAMILIES = ("uniform", "complement", "drift")
BATCHES = (1, 2, 4, 8, 16, 128)
FIELDS = ("family", "seed", "batch", "bins", "lower_bound", "median_delay", "p95_delay", "max_delay")


def sample(family, seed):
    r = Random(seed)
    if family == "uniform":
        return [r.randint(1, 99) for _ in range(128)]
    if family == "complement":
        parts = []
        for _ in range(64):
            x = r.randint(21, 45)
            parts.extend([x, 100-x])
        r.shuffle(parts)
        return parts
    if family == "drift":
        return [r.randint(15, 40) if i // 16 % 2 == 0 else r.randint(60, 85) for i in range(128)]
    raise ValueError(f"unknown family {family}")


def observe(sizes, batch):
    events = list(placements(sizes, 100, batch))
    delays = sorted(x.released - x.arrival for x in events)
    return dict(bins=1 + max(x.bin for x in events), lower_bound=lower_bound(sizes, 100),
                median_delay=median(delays), p95_delay=delays[ceil(.95 * len(delays)) - 1],
                max_delay=max(delays))


def run(directory):
    directory.mkdir(parents=True, exist_ok=True)
    rows, findings, controls = [], {}, []
    for family in FAMILIES:
        deltas = []
        for seed in range(40):
            sizes = sample(family, seed)
            scores = {}
            for batch in BATCHES:
                obs = observe(sizes, batch)
                rows.append(dict(family=family, seed=seed, batch=batch, **obs))
                scores[batch] = obs["bins"]
            deltas.append(scores[1] - scores[8])
        worst = deltas.index(min(deltas))
        findings[family] = dict(mean_saved=mean(deltas), wins=sum(v > 0 for v in deltas),
                                ties=deltas.count(0), losses=sum(v < 0 for v in deltas),
                                worst_saved=deltas[worst], worst_seed=worst)
        cert = certificate(sample(family, worst), 100, 8)
        verify(cert)
        (directory / f"worst-{family}.json").write_text(json.dumps(cert) + "\n")
        items = sample(family, 0)
        shuffled = items.copy()
        Random(404).shuffle(shuffled)
        for name, order in (("ascending",sorted(items)), ("descending",sorted(items,reverse=True)),
                            ("shuffled",shuffled)):
            controls.append(dict(family=family, order=name, bins1=observe(order,1)["bins"], bins8=observe(order,8)["bins"]))
    for filename, fields, records in [("trials.csv", FIELDS, rows),
                                      ("order-control.csv", tuple(controls[0]), controls)]:
        with (directory / filename).open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
            writer.writeheader()
            writer.writerows(records)
    write_analysis(directory, rows, sample)
    supported = sum(v["mean_saved"] > 0 for v in findings.values()) >= 2
    result = dict(hypothesis_supported_on_test_set=supported, families=findings)
    (directory / "summary.json").write_text(json.dumps(result, indent=2) + "\n")
    return result

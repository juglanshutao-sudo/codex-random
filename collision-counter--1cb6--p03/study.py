"""Paired Count-Min Sketch experiment. The core and CLI use only Python's standard library."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import random
from collections import Counter, defaultdict
from pathlib import Path
from statistics import fmean

FREQUENCIES = (2,) * 80 + (11,) * 32 + (64,) * 16
SEEDS = range(41000, 41016)
ORDERS = ("rare-first", "heavy-first", "shuffled")
TIERS = {2: "rare", 11: "middle", 64: "heavy"}
RAW_FIELDS = ("width", "depth", "seed", "order", "key", "tier", "truth",
              "buckets", "standard", "conservative")


class Sketch:
    def __init__(self, width, depth, conservative=False):
        self.rows = [[0] * width for _ in range(depth)]
        self.conservative = conservative

    def query(self, buckets):
        return min(row[b] for row, b in zip(self.rows, buckets, strict=True))

    def update(self, buckets):
        minimum = self.query(buckets) if self.conservative else None
        for row, b in zip(self.rows, buckets, strict=True):
            if minimum is None or row[b] == minimum:
                row[b] += 1


def bucket_map(seed, width, depth=3):
    salts = [f"P03/{seed}/{row}".encode() for row in range(depth)]
    return [tuple(int.from_bytes(hashlib.blake2b(key.to_bytes(4, "big"), key=salt,
                                                 digest_size=8).digest(), "big") % width
                  for salt in salts) for key in range(len(FREQUENCIES))]


def stream(seed, order):
    keys = [key for key, count in enumerate(FREQUENCIES) for _ in range(count)]
    if order == "shuffled":
        random.Random(seed + 90000).shuffle(keys)
    elif order == "heavy-first":
        keys.reverse()
    elif order != "rare-first":
        raise ValueError(f"unknown order {order}")
    return keys


def records(width):
    for seed in SEEDS:
        buckets = bucket_map(seed, width)
        for order in ORDERS:
            standard, conservative = Sketch(width, 3), Sketch(width, 3, True)
            for key in stream(seed, order):
                standard.update(buckets[key])
                conservative.update(buckets[key])
            for key, truth in enumerate(FREQUENCIES):
                yield dict(width=width, depth=3, seed=seed, order=order, key=key,
                           tier=TIERS[truth], truth=truth, buckets="|".join(map(str, buckets[key])),
                           standard=standard.query(buckets[key]), conservative=conservative.query(buckets[key]))


def quantile(sorted_values, probability):
    position = (len(sorted_values) - 1) * probability
    lower, upper = math.floor(position), math.ceil(position)
    return sorted_values[lower] + (position - lower) * (sorted_values[upper] - sorted_values[lower])


def interval(differences):
    rng = random.Random(20261201)
    draws = sorted(fmean(rng.choices(differences, k=len(differences))) for _ in range(2000))
    return quantile(draws, 0.025), quantile(draws, 0.975)


def summarize(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[row["order"], row["tier"]].append(row)
    for (order, tier), group in groups.items():
        errors = {name: [r[name] - r["truth"] for r in group]
                  for name in ("standard", "conservative")}
        differences = defaultdict(list)
        for row in group:
            differences[row["seed"]].append(row["standard"] - row["conservative"])
        seed_means = [fmean(values) for _, values in sorted(differences.items())]
        lo, hi = interval(seed_means)
        yield dict(order=order, tier=tier, pairs=len(group),
                   standard_mae=fmean(errors["standard"]), conservative_mae=fmean(errors["conservative"]),
                   standard_exact=errors["standard"].count(0) / len(group),
                   conservative_exact=errors["conservative"].count(0) / len(group),
                   gain=fmean(seed_means), ci_low=lo, ci_high=hi)


def conclusions(rows, summaries):
    rare = next(r for r in summaries if (r["order"], r["tier"]) == ("shuffled", "rare"))
    reduction = rare["gain"] / rare["standard_mae"] if rare["standard_mae"] else None
    comparisons = defaultdict(dict)
    for row in rows:
        comparisons[row["seed"], row["key"]][row["order"]] = row["conservative"]
    changed = sum(values["rare-first"] != values["heavy-first"] for values in comparisons.values())
    share = changed / len(comparisons)
    return dict(width=rows[0]["width"], depth=3, seeds=len(SEEDS), paired_rows=len(rows),
                h1_rare_reduction=reduction, h1_supported=None if reduction is None else reduction >= 0.25,
                h2_changed=changed, h2_pairs=len(comparisons), h2_share=share, h2_supported=share >= 0.05)


def save_csv(path, fields, rows):
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def run(width, out):
    if width < 1 or width > 65536:
        raise ValueError("width must be in 1..65536")
    out.mkdir(parents=True, exist_ok=True)
    rows = list(records(width))
    groups = list(summarize(rows))
    decision = conclusions(rows, groups)
    save_csv(out / "raw.csv", RAW_FIELDS, rows)
    save_csv(out / "summary.csv", groups[0].keys(), groups)
    (out / "results.json").write_text(json.dumps(decision, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(decision))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--width", type=int, default=32, help="counters per row, default 32")
    parser.add_argument("--out", type=Path, default=Path("evidence/main"))
    args = parser.parse_args()
    run(args.width, args.out)

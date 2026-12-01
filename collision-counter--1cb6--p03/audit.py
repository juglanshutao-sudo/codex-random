"""Independently rebuild paired estimates, validate protocol coverage and reconstruct reported metrics."""
import argparse
import csv
import hashlib
import json
import math
import random
from collections import Counter, defaultdict
from pathlib import Path
from statistics import fmean


def require(condition, message):
    if not condition:
        raise ValueError(message)


def audit(folder):
    with (folder / "raw.csv").open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    require(len(rows) == 16 * 3 * 128, "incomplete paired dataset")
    width = int(rows[0]["width"])
    counts = {key: 2 if key < 80 else 11 if key < 112 else 64 for key in range(128)}
    sequence = list(Counter(counts).elements())
    tiers = {2: "rare", 11: "middle", 64: "heavy"}
    orders = ("rare-first", "heavy-first", "shuffled")
    blocks = defaultdict(dict)
    for row in rows:
        seed, key = int(row["seed"]), int(row["key"])
        idx = (seed, row["order"])
        require(key not in blocks[idx], f"repeated row {(idx, key)}")
        blocks[idx][key] = row
    expected = {(s, o) for s in range(41000, 41016) for o in orders}
    require(set(blocks) == expected, "unexpected seed or order")
    by_cell = defaultdict(list)
    seed_gains = defaultdict(list)
    changed = 0
    for seed in range(41000, 41016):
        touched = {}
        mass = Counter()
        for key, frequency in counts.items():
            cells = []
            for r in range(3):
                digest = hashlib.blake2b(key.to_bytes(4, "big"), digest_size=8,
                                         key=f"P03/{seed}/{r}".encode()).hexdigest()
                cells.append((r, int(digest, 16) % width))
            touched[key] = cells
            for cell in cells:
                mass[cell] += frequency
        for order in orders:
            group = blocks[seed, order]
            require(set(group) == set(counts), "incomplete key coverage")
            events = sequence.copy()
            if order == "shuffled":
                random.Random(seed + 90000).shuffle(events)
            elif order == "heavy-first":
                events.reverse()
            table = Counter()
            for key in events:
                cells = touched[key]
                target = 1 + min(table[cell] for cell in cells)
                for cell in cells:
                    table[cell] = max(table[cell], target)
            for key, row in group.items():
                cells = touched[key]
                truth = counts[key]
                normal, cu = int(row["standard"]), int(row["conservative"])
                require(int(row["width"]) == width and int(row["depth"]) == 3, "layout mismatch")
                require(int(row["truth"]) == truth and row["tier"] == tiers[truth], "truth/stratum mismatch")
                require([int(b) for b in row["buckets"].split("|")] == [b for _, b in cells], "hash mismatch")
                require(normal == min(mass[cell] for cell in cells), "standard collision oracle mismatch")
                require(cu == min(table[cell] for cell in cells), "conservative replay mismatch")
                require(truth <= cu <= normal, "pointwise bound violated")
                by_cell[order, tiers[truth]].append((normal - truth, cu - truth))
                seed_gains[order, tiers[truth], seed].append(normal - cu)
        changed += sum(blocks[seed, orders[0]][k]["conservative"] !=
                       blocks[seed, orders[1]][k]["conservative"] for k in counts)
    with (folder / "summary.csv").open(encoding="utf-8", newline="") as handle:
        summaries = list(csv.DictReader(handle))
    require(len(summaries) == 9 and {(r["order"], r["tier"]) for r in summaries} == set(by_cell),
            "incomplete summary")
    for row in summaries:
        pairs = by_cell[row["order"], row["tier"]]
        require(int(row["pairs"]) == len(pairs), "sample size mismatch")
        standard, cu = zip(*pairs)
        expected = {"standard_mae": fmean(standard), "conservative_mae": fmean(cu),
                    "standard_exact": standard.count(0) / len(cu), "conservative_exact": cu.count(0) / len(cu),
                    "gain": fmean(a - b for a, b in pairs)}
        seed_means = [fmean(seed_gains[row["order"], row["tier"], seed]) for seed in range(41000, 41016)]
        rng = random.Random(20261201)
        draws = sorted(fmean(seed_means[int(rng.random() * 16)] for _ in range(16)) for _ in range(2000))
        for field, quantile in (("ci_low", 0.025), ("ci_high", 0.975)):
            pos = quantile * (len(draws) - 1)
            frac = pos % 1
            expected[field] = (1 - frac) * draws[int(pos)] + frac * draws[math.ceil(pos)]
        for field, value in expected.items():
            require(math.isclose(float(row[field]), value, abs_tol=1e-12), f"{field} mismatch")
    result = json.loads((folder / "results.json").read_text(encoding="utf-8"))
    std, cu = zip(*by_cell["shuffled", "rare"])
    reduction = 1 - sum(cu) / sum(std) if sum(std) else None
    require(result["width"] == width and result["depth"] == 3 and result["seeds"] == 16 and
            result["paired_rows"] == len(rows), "result metadata mismatch")
    require(result["h2_pairs"] == 2048 and result["h2_changed"] == changed and
            result["h2_share"] == changed / 2048 and result["h2_supported"] == (changed / 2048 >= 0.05),
            "order outcome mismatch")
    require((result["h1_rare_reduction"] is None if reduction is None else
             math.isclose(result["h1_rare_reduction"], reduction, abs_tol=1e-12)) and
            result["h1_supported"] == (None if reduction is None else reduction >= 0.25),
            "rare-key outcome mismatch")
    return f"Verified {len(rows)} pairs, {len(by_cell)} summaries, width {width}, both hypotheses."


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    print(audit(parser.parse_args().folder))

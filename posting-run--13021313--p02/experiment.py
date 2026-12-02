"""Generate paired posting lists, verify queries, and write per-cell measurements."""
import argparse
from bisect import bisect_left
import csv
from hashlib import sha256
from math import ceil
from pathlib import Path
from random import Random
from struct import pack

from posting import FORMATS, Index, encode

SEEDS = (11, 23, 37, 53, 71)
UNIVERSE = 65536
N = 1024
CLUSTER = 32


def sample_ids(seed, eighths, universe=UNIVERSE, n=N):
    rng = Random(seed)
    ids = set()
    for _ in range(n * eighths // (8 * CLUSTER)):
        while True:
            start = rng.randrange(universe - CLUSTER + 1)
            block = range(start, start + CLUSTER)
            if ids.isdisjoint(block):
                ids.update(block)
                break
    while len(ids) < n:
        ids.add(rng.randrange(universe))
    return sorted(ids)


def queries(ids, seed, length=32):
    rng = Random(1000 + seed)
    for _ in range(96):
        lo = rng.randrange(UNIVERSE - length + 1)
        yield "uniform", lo, lo + length
        anchor = rng.choice(ids)
        lo = min(max(0, anchor - rng.randrange(length)), UNIVERSE - length)
        yield "anchored", lo, lo + length


def measure(ids, trace, width, codec):
    blob = encode(ids, UNIVERSE, width, codec)
    idx = Index(blob)
    if idx.read(0, UNIVERSE)[0] != ids:
        raise AssertionError("full decode mismatch")
    work = {"uniform": [], "anchored": []}
    for mode, lo, hi in trace:
        result, scanned = idx.read(lo, hi)
        if result != ids[bisect_left(ids, lo):bisect_left(ids, hi)]:
            raise AssertionError((mode, lo, hi, codec, width))
        work[mode].append(scanned)
    return dict(total_bytes=len(blob), header_and_directory=idx.base,
                payload_bytes=idx.payload_size, queries_checked=len(trace),
                **{f"{key}_p95": sorted(values)[ceil(.95 * len(values)) - 1]
                   for key, values in work.items()})


def rows():
    for seed in SEEDS:
        perm = list(range(UNIVERSE))
        Random(seed + 2000).shuffle(perm)
        for fraction in range(9):
            original = sample_ids(seed, fraction)
            for layout, ids in [("original", original),
                                ("permuted", sorted(perm[i] for i in original))]:
                trace = list(queries(ids, seed))
                source_hash = sha256(pack(f"<{len(ids)}I", *ids)).hexdigest()[:16]
                for width in (256, 1024, 4096):
                    for codec in FORMATS:
                        yield dict(seed=seed, cluster_eighths=fraction, layout=layout,
                                   page_ids=width, codec=codec, id_hash=source_hash,
                                   **measure(ids, trace, width, codec))


def save(rows, out):
    out.parent.mkdir(parents=True, exist_ok=True)
    iterator = iter(rows)
    first = next(iterator)
    with out.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=first.keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerow(first)
        writer.writerows(iterator)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("evidence/cells.csv"))
    args = parser.parse_args()
    save(rows(), args.out)
    print(f"Wrote {args.out}")

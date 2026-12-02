"""Post-protocol sensitivity study of packetization, occupancy, and request width."""
from bisect import bisect_left
from math import ceil
from pathlib import Path
import argparse
import csv
from statistics import median
from struct import pack

from experiment import SEEDS, UNIVERSE, queries, sample_ids, save
from posting import HEADER, Index, bitmap, encode


def shortest_packets(buf):
    """Return a minimum-length legal fill/literal stream by dynamic programming.

    Every encoding of a prefix ending at 'end' finishes with a literal span
    of up to 128 bytes or a zero/ones run of up to 64. Try each possible
    final packet via its predecessor cost, and store one cheapest choice.
    """
    count = len(buf)
    cost = [0] + [count * 2 + 1] * count
    previous = [None] * (count + 1)
    literal_price = [0] * (count + 1)
    run = 0
    for end in range(1, count + 1):
        # Literal cost = cost[start] + 1 + end - start.
        minimum = max(0, end - 128)
        prices = literal_price[minimum:end]
        low = min(prices)
        start = minimum + prices.index(low)
        cost[end] = end + 1 + low
        previous[end] = (start, True)
        value = buf[end - 1]
        if value in (0, 255):
            run = min(run + 1, 64) if end >= 2 and buf[end - 2] == value else 1
            prices = cost[end - run:end]
            low = min(prices)
            if 1 + low < cost[end]:
                cost[end] = 1 + low
                previous[end] = (end - run + prices.index(low), False)
        else:
            run = 0
        literal_price[end] = cost[end] - end
    chunks = []
    end = count
    while end:
        start, literal = previous[end]
        length = end - start
        if literal:
            chunks.append(bytes([length - 1]) + buf[start:end])
        else:
            chunks.append(bytes([(128 if buf[start] == 0 else 192) + length - 1]))
        end = start
    return b"".join(reversed(chunks))


def shortest_index(ids, width):
    payload = bytearray()
    offsets = [0]
    for page in range(0, UNIVERSE, width):
        local = ids[bisect_left(ids, page):bisect_left(ids, page + width)]
        if local:
            buf = bitmap((i - page for i in local), min(width, UNIVERSE - page))
            payload.extend(shortest_packets(buf))
        offsets.append(len(payload))
    return HEADER.pack(b"PR01", 1, UNIVERSE, width) + pack(f"<{len(offsets)}I", *offsets) + payload


def sensitivity_rows():
    width = 1024
    for seed in SEEDS:
        for n in (256, 1024, 8192):
            for frac in range(9):
                ids = sample_ids(seed, frac, n=n)
                blobs = {codec: encode(ids, UNIVERSE, width, codec) for codec in ("raw", "fill", "gap")}
                blobs["minfill"] = shortest_index(ids, width)
                if len(blobs["minfill"]) > len(blobs["fill"]):
                    raise AssertionError("optimal packetizer exceeded greedy encoder")
                for codec, blob in blobs.items():
                    idx = Index(blob)
                    if idx.read(0, UNIVERSE)[0] != ids:
                        raise AssertionError("incorrect complete posting list")
                    for length in (1, 32, 512):
                        work = {"uniform": [], "anchored": []}
                        for mode, lo, hi in queries(ids, seed, length):
                            values, read = idx.read(lo, hi)
                            if values != ids[bisect_left(ids, lo):bisect_left(ids, hi)]:
                                raise AssertionError("range disagreement")
                            work[mode].append(read)
                        yield dict(seed=seed, n=n, cluster_eighths=frac, codec=codec,
                                   query_width=length, total_bytes=len(blob),
                                   **{f"{k}_p95": sorted(v)[ceil(.95 * len(v)) - 1] for k, v in work.items()})


def report(path):
    with path.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    print("Signs in fraction order 0/8 to 8/8. + means gap is smaller.")
    for n in (256, 1024, 8192):
        for mode in ("fill", "minfill"):
            signs = []
            for seed in SEEDS:
                cells = {(int(r["cluster_eighths"]), r["codec"]): int(r["total_bytes"]) for r in rows
                         if int(r["n"]) == n and int(r["seed"]) == seed and int(r["query_width"]) == 32}
                diffs = [cells[k, mode] - cells[k, "gap"] for k in range(9)]
                signs.append("".join("+" if d > 0 else "-" if d < 0 else "0" for d in diffs))
            print(f"n={n} {mode}", *signs)
    print("\nAt n=1024 and a cluster quota of 5/8, median per-seed anchored p95 payload bytes:")
    for length in (1, 32, 512):
        parts = []
        for codec in ("gap", "fill", "minfill", "raw"):
            subset = [int(r["anchored_p95"]) for r in rows if int(r["n"]) == 1024 and
                      int(r["cluster_eighths"]) == 5 and int(r["query_width"]) == length and r["codec"] == codec]
            parts.append(f"{codec}={median(subset)}")
        print(length, *parts)
    print(f"Rows {len(rows)}; verified short queries {len(rows) * 192}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("evidence/sensitivity.csv"))
    args = parser.parse_args()
    save(sensitivity_rows(), args.out)
    report(args.out)

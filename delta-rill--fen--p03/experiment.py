"""Reproduce the preregistered paired experiment. Only Python's standard library is used."""
import argparse
import csv
import hashlib
import itertools
import random
import statistics
from pathlib import Path

from rill import encode, decode

BLOCKS = (4, 32, 128, 1024)
SCENARIOS = ("geometric", "outage", "shift", "zeros", "short", "threshold")


def geometric(rng):
    value = 0
    while rng.randrange(4):
        value += 1
    return value


def sequence(scenario, seed):
    rng = random.Random(seed)
    if scenario == "geometric":
        gaps = [geometric(rng) for _ in range(1024)]
    elif scenario == "outage":
        gaps = []
        for _ in range(32):
            block = [geometric(rng) for _ in range(32)]
            block[rng.randrange(32)] = rng.randrange(1 << 25, 1 << 26)
            gaps.extend(block)
    elif scenario == "shift":
        gaps = [geometric(rng) if i // 101 % 2 == 0 else rng.randrange(4096, 8192)
                for i in range(1024)]
    elif scenario == "zeros":
        gaps = [0] * 1024
    elif scenario == "short":
        gaps = [0] * 2
    elif scenario == "threshold":
        gaps = [0, 1, 126, 127, 128, 129, 16383, 16384] * 16
    else:
        raise ValueError("unknown scenario")
    return list(itertools.accumulate(gaps, initial=1704067200000))


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)


def measure(stamps, scenario, seed, codec, block):
    trace_hash = hashlib.sha256(b"".join(v.to_bytes(8, "big") for v in stamps)).hexdigest()
    data, b = encode(stamps, codec, block)
    if decode(data) != stamps:
        raise RuntimeError(f"round trip failed for {scenario}/{seed}/{codec}/{block}")
    return dict(scenario=scenario, seed=seed, deltas=len(stamps)-1, input_sha256=trace_hash,
                codec=codec, block=(block if codec != "leb" else 0), common_bytes=b.common,
                config_bytes=b.config, tag_bytes=b.tags, payload_bits=b.payload_bits,
                padding_bits=b.pad_bits, file_bytes=len(data), file_sha256=hashlib.sha256(data).hexdigest(),
                roundtrip=1)


def summary(rows):
    groups = {}
    for row in rows:
        groups.setdefault((row["scenario"], row["seed"]), {})[(row["codec"], row["block"])] = row
    pairs = {}
    for (scenario, seed), group in groups.items():
        base = group["leb", 0]
        for block in BLOCKS:
            row = group["rice", block]
            delta = 8 * (row["file_bytes"] - base["file_bytes"]) / row["deltas"]
            pairs.setdefault((scenario, block, "rice_minus_leb"), []).append(delta)
        if scenario == "shift":
            diff = 8 * (group["rice", 32]["file_bytes"] - group["rice", 1024]["file_bytes"]) / base["deltas"]
            pairs.setdefault((scenario, 32, "rice32_minus_rice1024"), []).append(diff)
    return [dict(scenario=s, block=b, contrast=c, seeds=len(ds),
                 mean_bits_per_delta=f"{statistics.mean(ds):.6f}",
                 min_bits_per_delta=f"{min(ds):.6f}", max_bits_per_delta=f"{max(ds):.6f}",
                 negative=sum(d < 0 for d in ds), zero=sum(d == 0 for d in ds),
                 positive=sum(d > 0 for d in ds))
            for (s,b,c),ds in pairs.items()]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    rows = []
    for scenario in SCENARIOS:
        seeds = range(16) if scenario in SCENARIOS[:3] else (0,)
        for seed in seeds:
            stamps = sequence(scenario, seed)
            rows.append(measure(stamps, scenario, seed, "leb", 1))
            rows.extend(measure(stamps, scenario, seed, "rice", b) for b in BLOCKS)
    result = summary(rows)
    write_csv(args.out / "runs.csv", rows)
    write_csv(args.out / "summary.csv", result)
    for item in result:
        if item["block"] == 32:
            print(item["scenario"], item["contrast"], item["mean_bits_per_delta"],
                  f'[{item["min_bits_per_delta"]}, {item["max_bits_per_delta"]}]')


if __name__ == "__main__":
    main()

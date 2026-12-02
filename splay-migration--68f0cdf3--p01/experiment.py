"""Regenerate all observations from a fresh tree for each trace."""
import argparse
from collections import Counter
import csv
import gzip
from io import TextIOWrapper
import json
from pathlib import Path
import random

from three_keys import oracle
from splay import replay


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def permutations(counts, prefix):
    if sum(counts) == 0:
        yield tuple(prefix)
        return
    for key, copies in enumerate(counts):
        if copies:
            counts[key] -= 1
            prefix.append(key)
            yield from permutations(counts, prefix)
            prefix.pop()
            counts[key] += 1


def exhaustive(out):
    gaps = Counter()
    with (out / "all-orders.csv.gz").open("wb") as raw:
        with gzip.GzipFile(filename="", fileobj=raw, mode="wb", mtime=0) as zipped:
            with TextIOWrapper(zipped, encoding="utf-8", newline="") as stream:
                writer = csv.writer(stream, lineterminator="\n")
                writer.writerow(["order", "fixed", "comparisons", "rotations", "gap_lambda1"])
                for trace in permutations([4, 4, 4], []):
                    costs, _, _ = replay(3, trace, audit=True)
                    obs = (costs.fixed, costs.comparisons, costs.rotations)
                    if obs != oracle(trace):
                        raise AssertionError((trace, obs, oracle(trace)))
                    gap = costs.comparisons + costs.rotations - costs.fixed
                    gaps[gap] += 1
                    writer.writerow(["".join(map(str, trace)), *obs, gap])
    return dict(orders=gaps.total(), gap_histogram=dict(sorted(gaps.items())),
                wins=sum(v for k, v in gaps.items() if k < 0), ties=gaps[0],
                losses=sum(v for k, v in gaps.items() if k > 0))


def workloads(size, copies):
    grouped = [key for key in range(size) for _ in range(copies)]
    yield "grouped", None, grouped
    yield "scan", None, list(range(size)) * copies
    for seed in range(1, 9):
        shuffled = grouped.copy()
        random.Random(seed).shuffle(shuffled)
        yield "shuffle", seed, shuffled


def generate(out):
    out.mkdir(parents=True, exist_ok=True)
    summary = exhaustive(out)
    if summary["orders"] != 34650:
        raise AssertionError(summary)
    rows = []
    with (out / "workloads.jsonl").open("w", encoding="utf-8") as raw:
        for size in (7, 31, 127):
            for mode, seed, trace in workloads(size, 8):
                if Counter(trace) != {key: 8 for key in range(size)}:
                    raise AssertionError("访问直方图不匹配")
                costs, _, _ = replay(size, trace, audit=True)
                row = dict(size=size, copies=8, mode=mode, seed=seed, **costs.report(1))
                rows.append(row)
                raw.write(json.dumps(dict(**row, trace=trace), separators=(",", ":")) + "\n")
    write_json(out / "experiment.json", dict(exhaustive=summary, workloads=rows))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="生成完整 CSV、原始轨迹与可核对的摘要")
    parser.add_argument("out", type=Path)
    generate(parser.parse_args().out)

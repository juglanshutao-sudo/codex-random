#!/usr/bin/env python3
"""Reproduce space/time measurements, while checking every timed query."""
import argparse
import gc
import hashlib
import json
from pathlib import Path
import platform
import random
import statistics
from tempfile import TemporaryDirectory
from time import perf_counter_ns
import tracemalloc

from fmindex import FMIndex

DEFAULT_FILE = Path(__file__).resolve().parent / "examples" / "cc0-1.0.txt"


def overlap_offsets(data, needle):
    if not needle:
        return list(range(len(data) + 1))
    offsets, start = [], 0
    while True:
        found = data.find(needle, start)
        if found < 0:
            return offsets
        offsets.append(found)
        start = found + 1


def timed_pass(function, patterns, rounds):
    elapsed = []
    for _ in range(rounds):
        start = perf_counter_ns()
        for needle in patterns:
            function(needle)
        elapsed.append((perf_counter_ns() - start) / 1000 / len(patterns))
    return round(statistics.median(elapsed), 3)


def measured_memory(function):
    gc.collect()
    tracemalloc.start()
    try:
        target = function()
        gc.collect()
        steady, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    return target, steady, peak


def cpu_model():
    info = Path("/proc/cpuinfo")
    if info.exists():
        for line in info.read_text().splitlines():
            if line.startswith("model name"):
                return line.partition(":")[2].strip()
    return platform.machine()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=DEFAULT_FILE)
    parser.add_argument("--rounds", type=int, default=7)
    args = parser.parse_args()
    if args.rounds < 1:
        parser.error("--rounds must be positive")
    data = args.source.read_bytes()
    if not data:
        parser.error("benchmark needs a nonempty corpus")
    rng = random.Random(819)
    patterns = [b"Copyright", b"Affirmer", b"the", b"work", b"Rights",
                b"not present in the source text", b"CC0", b"and"]
    for _ in range(24):
        start = rng.randrange(len(data))
        patterns.append(data[start:start + rng.randint(3, 12)])
    oracle = [overlap_offsets(data, p) for p in patterns]
    report = dict(source=args.source.name, source_bytes=len(data), sha256=hashlib.sha256(data).hexdigest(),
                  python=platform.python_version(), machine=platform.machine(), cpu=cpu_model(),
                  seed=819, rounds=args.rounds, queries=len(patterns), total_hits=sum(map(len, oracle)),
                  naive_locate_us=timed_pass(lambda p: overlap_offsets(data, p), patterns, args.rounds),
                  configs=[])
    with TemporaryDirectory() as folder:
        path = Path(folder) / "shelf"
        for k, s in [(16, 4), (64, 4), (64, 16), (64, 64), (256, 64)]:
            start = perf_counter_ns()
            index = FMIndex.build(data, k, s)
            index.save(path)
            build_ms = (perf_counter_ns() - start) / 1e6
            del index
            built_index, retained_build_bytes, build_peak = measured_memory(lambda: FMIndex.build(data, k, s))
            del built_index
            start = perf_counter_ns()
            index = FMIndex.load(path)
            reopen_ms = (perf_counter_ns() - start) / 1e6
            del index
            index, resident, reopen_peak = measured_memory(lambda: FMIndex.load(path))
            for pattern, expected in zip(patterns, oracle):
                if index.locate(pattern) != expected or index.count(pattern) != len(expected):
                    raise RuntimeError(f"oracle mismatch: {pattern!r}, k={k}, s={s}")
            report["configs"].append(dict(rank_stride=k, sample_stride=s, file_bytes=path.stat().st_size,
                resident_python_bytes=resident, built_python_bytes=retained_build_bytes,
                build_peak_python_bytes=build_peak,
                reopen_peak_python_bytes=reopen_peak, build_save_ms=round(build_ms, 3),
                verified_reopen_ms=round(reopen_ms, 3),
                count_us=timed_pass(index.count, patterns, args.rounds),
                locate_us=timed_pass(index.locate, patterns, args.rounds)))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()

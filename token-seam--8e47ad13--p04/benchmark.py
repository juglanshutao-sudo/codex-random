"""Paired benchmark. Raw time trials and peak allocation trials are disjoint."""
import argparse
import csv
import gc
import json
from pathlib import Path
import platform
from random import Random
from statistics import median
import sys
from time import perf_counter_ns
import tracemalloc

import alignment

WORDS = "open west east north river park arrive evening gate line hall ticket fair enter room school view hold".split()
FAMILIES = ("sparse", "periodic", "rewrite", "skew")
FIELDS = ("family", "n", "seed", "old_len", "new_len", "method", "trial", "metric", "value",
          "cost", "columns", "same_path", "replay_ok")


def sample(family, n, seed):
    rng = Random(seed * 1009 + n)
    old = rng.choices(WORDS, k=n)
    if family == "sparse":
        new = old.copy()
        for i in rng.sample(range(n), max(1, n // 20)):
            new[i] = "deferred"
    elif family == "periodic":
        block = rng.sample(WORDS, 4)
        old = [block[i % 4] for i in range(n)]
        displacement = rng.randrange(1, 4)
        new = old[displacement:] + old[:displacement]
    elif family == "rewrite":
        new = rng.choices(WORDS, k=n)
    elif family == "skew":
        new = old[::16]
        if seed == 23:
            old, new = new, old
    else:
        raise ValueError(f"unknown family {family}")
    return old, new


def record(writer, family, n, seed, repeats):
    old, new = sample(family, n, seed)
    engines = {"full": alignment.full, "seam": alignment.seam}
    refs = {name: fn(old, new) for name, fn in engines.items()}  # Untimed warm-up.
    if alignment.cost(refs["full"]) != alignment.cost(refs["seam"]):
        raise ValueError("algorithms disagree on cost")
    same = int(refs["full"] == refs["seam"])
    def row(method, trial, metric, value, path):
        ok = alignment.replay(old, path) == new
        if not ok or path != refs[method]:
            raise ValueError("replay or deterministic reconstruction failed")
        writer.writerow((family, n, seed, len(old), len(new), method, trial, metric, value,
                         alignment.cost(path), len(path), same, int(ok)))

    for trial in range(repeats):
        order = ("full", "seam") if (seed + trial) % 2 else ("seam", "full")
        for method in order:
            gc.collect()
            started = perf_counter_ns()
            path = engines[method](old, new)
            elapsed = perf_counter_ns() - started
            row(method, trial + 1, "time_ns", elapsed, path)
            del path
    for method, fn in engines.items():
        gc.collect()
        tracemalloc.start()
        try:
            path = fn(old, new)
            _, peak = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        row(method, 1, "peak_bytes", peak, path)
        del path


def summarize(rows):
    groups = {}
    for r in rows:
        key = (r["family"], int(r["n"]), int(r["seed"]))
        grouped = groups.setdefault(key, {})
        grouped.setdefault((r["method"], r["metric"]), []).append(int(r["value"]))
    print("family,n,seed,full_ms,seam_ms,full_peak_B,seam_peak_B,peak_ratio_full_over_seam")
    for (family, n, seed), group in groups.items():
        full_ms, seam_ms = [median(group[k, "time_ns"]) / 1e6 for k in ("full", "seam")]
        fp, sp = [int(median(group[k, "peak_bytes"])) for k in ("full", "seam")]
        print(f"{family},{n},{seed},{full_ms:.4f},{seam_ms:.4f},{fp},{sp},{fp/sp:.3f}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="cmd", required=True)
    run = commands.add_parser("run")
    run.add_argument("--sizes", type=int, nargs="+", default=[64, 128, 256])
    run.add_argument("--seeds", type=int, nargs="+", default=[11, 23, 47])
    run.add_argument("--repeats", type=int, default=5)
    summary = commands.add_parser("summary")
    summary.add_argument("csv_file", type=Path)
    commands.add_parser("environment")
    args = parser.parse_args()
    if args.cmd == "environment":
        print(json.dumps({"python": sys.version, "platform": platform.platform(),
                          "implementation": platform.python_implementation(),
                          "timer": "perf_counter_ns", "memory": "tracemalloc peak bytes"},
                         indent=2))
    elif args.cmd == "summary":
        with args.csv_file.open(encoding="utf-8", newline="") as stream:
            summarize(csv.DictReader(stream))
    else:
        if min(args.sizes) < 4 or args.repeats < 1:
            parser.error("sizes must be >= 4 and repeats must be >= 1")
        writer = csv.writer(sys.stdout, lineterminator="\n")
        writer.writerow(FIELDS)
        for family in FAMILIES:
            for n in args.sizes:
                for seed in args.seeds:
                    record(writer, family, n, seed, args.repeats)


if __name__ == "__main__":
    main()

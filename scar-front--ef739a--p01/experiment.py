"""Frozen workloads, individual measurements and preregistered decision rules."""
import csv
import gc
import gzip
import hashlib
import json
import os
import platform
import random
import statistics
import sys
import tempfile
import time
import tracemalloc
from collections import defaultdict
from pathlib import Path

from lcs import METHODS, dense, match_count

LENGTHS = (128, 512, 1024)
SEEDS = (11, 23, 37)


def cases():
    for n in LENGTHS:
        for index, load in enumerate((0, 0.25, 1, 4, 16, 64, n)):
            if load < 1:
                shared = int(n * load)
                first = list(range(n))
                second = list(range(shared)) + list(range(n, 2 * n - shared))
            else:
                first = [i // load for i in range(n)]
                second = list(first)
            for seed in SEEDS:
                for order in ("shuffled", "reversed"):
                    rng = random.Random(n * 10000 + index * 100 + seed)
                    labels = list(range(max(first + second) + 1))
                    rng.shuffle(labels)
                    left = [labels[x] for x in first]
                    right = [labels[x] for x in second]
                    if order == "shuffled":
                        rng.shuffle(left)
                        rng.shuffle(right)
                    else:
                        right.reverse()
                    yield {"id": f"{n}-{load}-{seed}-{order}", "n": n,
                           "load": load, "R": int(n * load), "seed": seed,
                           "order": order, "left": left, "right": right}


def measurement(method, left, right):
    cpu_start = time.process_time_ns()
    wall_start = time.perf_counter_ns()
    score = method(left, right)
    wall_ns = time.perf_counter_ns() - wall_start
    cpu_ns = time.process_time_ns() - cpu_start
    return score, cpu_ns, wall_ns


def peak_allocation(method, left, right):
    gc.collect()
    tracemalloc.start()
    try:
        method(left, right)
        return tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()


def csv_write(path, rows):
    with path.open("w", newline="", encoding="utf8") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)


def summarize(rows):
    ratios = defaultdict(list)
    for row in rows:
        key = (row["n"], row["load"], row["order"])
        ratios[key].append(row["sparse_cpu_median_ns"] / row["bit_cpu_median_ns"])
    medians = {k: statistics.median(v) for k, v in ratios.items()}
    levels, transitions = [], []
    for n in LENGTHS:
        loads = sorted({k[1] for k in medians if k[0] == n})
        for order in ("shuffled", "reversed"):
            prev = None
            for load in loads:
                ratio = medians[n, load, order]
                levels.append({"n": n, "order": order, "R_over_n": load,
                               "sparse_over_bit": ratio})
                if prev is not None and (prev[1] < 1) != (ratio < 1):
                    transitions.append({"n": n, "order": order, "from": prev[0],
                                        "to": load, "ratio_from": prev[1],
                                        "ratio_to": ratio})
                prev = load, ratio
    effects = {str(n): abs(medians[n, 16, "reversed"] /
                           medians[n, 16, "shuffled"] - 1) for n in (512, 1024)}
    disagreements = sum(row["oracle"] != row[method + "_score"] for row in rows
                        for method in METHODS)
    return {"cases": len(rows), "solver_disagreements": disagreements,
            "H1_workload": disagreements == 0,
            "H2_endpoints": all(medians[n, 0, "shuffled"] < 1 <
                                medians[n, n, "shuffled"] for n in (512, 1024)),
            "H3_order_change": all(value >= 0.25 for value in effects.values()),
            "relative_order_effect_at_16": effects,
            "median_ratios": levels, "adjacent_transitions": transitions}


def run_into(out):
    rows, trials = [], []
    with (out / "cases.jsonl.gz").open("wb") as file:
        with gzip.GzipFile(fileobj=file, mode="wb", mtime=0) as inputs:
            for case_index, case in enumerate(cases()):
                inputs.write((json.dumps(case, separators=(",", ":")) + "\n").encode())
                left, right = case["left"], case["right"]
                if match_count(left, right) != case["R"]:
                    raise RuntimeError("Generated workload missed its planned R")
                oracle = dense(left, right)
                row = {k: v for k, v in case.items() if k not in ("left", "right")}
                row["oracle"] = oracle
                timings = defaultdict(list)
                order = list(METHODS)
                for method in METHODS.values():
                    method(left, right)
                for trial in range(5):
                    trial_order = order if (case_index + trial) % 2 == 0 else order[::-1]
                    for rank, name in enumerate(trial_order, 1):
                        score, cpu_ns, wall_ns = measurement(METHODS[name], left, right)
                        trials.append({"id": case["id"], "trial": trial + 1,
                                       "rank": rank, "method": name, "score": score,
                                       "cpu_ns": cpu_ns, "wall_ns": wall_ns})
                        timings[name].append(cpu_ns)
                        row[name + "_score"] = score
                for name, method in METHODS.items():
                    row[name + "_cpu_median_ns"] = statistics.median(timings[name])
                    row[name + "_peak_bytes"] = peak_allocation(method, left, right)
                rows.append(row)
    csv_write(out / "pairs.csv", rows)
    csv_write(out / "trials.csv", trials)
    summary = summarize(rows)
    summary["solver_trial_disagreements"] = sum(
        trial["score"] != rows[i // 10]["oracle"] for i, trial in enumerate(trials))
    summary["H1_workload"] &= summary["solver_trial_disagreements"] == 0
    metadata = {"python": sys.version, "implementation": platform.python_implementation(),
                "platform": platform.platform(), "machine": platform.machine(),
                "cpu_clock": str(time.get_clock_info("process_time")),
                "wall_clock": str(time.get_clock_info("perf_counter")),
                "int_bits_per_digit": sys.int_info.bits_per_digit,
                "cpu_affinity_count": (len(os.sched_getaffinity(0))
                                       if hasattr(os, "sched_getaffinity") else None),
                "trials_per_method": 5, "warmups_per_method": 1,
                "protocol_sha256": hashlib.sha256(
                    Path(__file__).with_name("PROTOCOL.md").read_bytes()).hexdigest()}
    for filename, value in (("summary.json", summary), ("environment.json", metadata)):
        (out / filename).write_text(json.dumps(value, indent=2) + "\n", encoding="utf8")
    return summary


def benchmark(destination):
    destination = Path(destination)
    if destination.exists():
        raise ValueError(f"Choose a new output directory: {destination}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as temp:
        result_dir = Path(temp) / "results"
        result_dir.mkdir()
        summary = run_into(result_dir)
        result_dir.rename(destination)
    return summary

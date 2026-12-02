"""Balanced timing and a locally resolved match-density grid."""
import gzip
import hashlib
import json
import platform
import random
import statistics
import sys
import tempfile
import time
from collections import defaultdict
from pathlib import Path

from experiment import SEEDS, cases, csv_write
from lcs import METHODS, dense, match_count


def resolution_cases():
    for n in (512, 1024):
        blocks = n // 4
        for step in range(9):
            repeated = blocks * step // 8
            tokens = [symbol for symbol in range(repeated) for _ in range(4)]
            tokens.extend(range(repeated, repeated + n - 4 * repeated))
            load = 1 + 3 * step / 8
            for seed in SEEDS:
                for order in ("shuffled", "reversed"):
                    rng = random.Random(n * 10000 + step * 100 + seed)
                    labels = list(range(max(tokens) + 1))
                    rng.shuffle(labels)
                    left = [labels[token] for token in tokens]
                    right = list(left)
                    if order == "shuffled":
                        rng.shuffle(left)
                        rng.shuffle(right)
                    else:
                        right.reverse()
                    yield {"id": f"{n}-{load:g}-{seed}-{order}", "n": n,
                           "load": load, "R": int(n * load), "seed": seed,
                           "order": order, "left": left, "right": right}


def time_batch(fn, left, right, repeats):
    start_cpu = time.process_time_ns()
    start_wall = time.perf_counter_ns()
    for _ in range(repeats):
        answer = fn(left, right)
    wall = time.perf_counter_ns() - start_wall
    return answer, time.process_time_ns() - start_cpu, wall


def method_order(case_index, block):
    return ("bit", "sparse") if (case_index + block) % 2 else ("sparse", "bit")


def measurements(case, case_index):
    left, right = case['left'], case['right']
    repeats = 8 if case['load'] <= 16 else 1
    oracle = dense(left, right)
    if case['R'] != match_count(left, right):
        raise RuntimeError("Unexpected matching-pair count")
    for method in METHODS.values():
        method(left, right)
    rows = []
    for block in range(6):
        for rank, name in enumerate(method_order(case_index, block), 1):
            answer, cpu, wall = time_batch(METHODS[name], left, right, repeats)
            if answer != oracle:
                raise RuntimeError(f"{case['id']}: {name} {answer} != {oracle}")
            rows.append({"id": case['id'], "block": block + 1, "rank": rank,
                         "method": name, "calls": repeats, "score": answer,
                         "cpu_ns": cpu, "wall_ns": wall})
    times = {name: statistics.median(row["cpu_ns"] / repeats for row in rows
                                     if row["method"] == name) for name in METHODS}
    record = {k: v for k, v in case.items() if k not in ("left", "right")}
    record.update(oracle=oracle, sparse_ns=times["sparse"], bit_ns=times["bit"],
                  ratio=times["sparse"] / times["bit"])
    return record, rows


def classify(low, high):
    if high < 1 / 1.05:
        return "sparse"
    if low > 1.05:
        return "bit"
    return "near-or-mixed"


def summarize(records):
    bins = defaultdict(dict)
    for record in records:
        bins[record['n'], record['order'], record['load']][record['seed']] = record['ratio']
    levels, changes, previous = [], [], {}
    for (n, order, load), by_seed in sorted(bins.items()):
        ratios = list(by_seed.values())
        median = statistics.median(ratios)
        level = {"n": n, "order": order, "load": load, "seed_ratios": by_seed,
                 "low": min(ratios), "median": median, "high": max(ratios),
                 "classification": classify(min(ratios), max(ratios))}
        last = previous.get((n, order))
        if last is not None and (last["median"] < 1) != (median < 1):
            changes.append({"n": n, "order": order, "from": last["load"],
                            "to": load, "from_median": last["median"],
                            "to_median": median})
        previous[n, order] = level
        levels.append(level)
    return {"levels": levels, "adjacent_median_sign_changes": changes}


def calibrate(out):
    def noop(left, right):
        return 0
    rows = []
    for calls in (1, 8):
        for block in range(6):
            for name, fn in (("noop", noop), *METHODS.items()):
                score, cpu, wall = time_batch(fn, (), (), calls)
                rows.append({"name": name, "block": block + 1, "calls": calls,
                             "score": score, "cpu_ns": cpu, "wall_ns": wall})
    csv_write(out / 'calibration.csv', rows)


def run_study(study, destination):
    dest = Path(destination)
    if dest.exists():
        raise ValueError(f"Choose a new output directory: {dest}")
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as temp:
        out = Path(temp) / "results"
        out.mkdir()
        records, raw = [], []
        population = cases() if study == "balanced" else resolution_cases()
        with (out / "cases.jsonl.gz").open("wb") as src:
            with gzip.GzipFile(fileobj=src, mode="wb", mtime=0) as stream:
                for index, case in enumerate(population):
                    stream.write((json.dumps(case, separators=(",", ":")) + "\n").encode())
                    record, rows = measurements(case, index)
                    records.append(record)
                    raw.extend(rows)
        result = summarize(records)
        result.update(study=study, cases=len(records), batches=len(raw),
                      timed_calls=sum(r['calls'] for r in raw), python=sys.version,
                      platform=platform.platform(), clock=str(time.get_clock_info("process_time")),
                      method="median-of-six per-call CPU times, ratio per seed",
                      protocol_sha256=hashlib.sha256(
                          Path(__file__).with_name("SUPPLEMENT.md").read_bytes()).hexdigest())
        csv_write(out / 'pairs.csv', records)
        csv_write(out / 'trials.csv', raw)
        calibrate(out)
        (out / 'summary.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf8')
        out.rename(dest)
    return result

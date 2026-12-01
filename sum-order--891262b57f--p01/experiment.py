#!/usr/bin/env python3
"""Run an individual reduction or reproduce the preregistered trial."""
import argparse
import csv
import gzip
import io
import json
import math
import os
import platform
import random
import shutil
import statistics
import sys
import tempfile
import time
from pathlib import Path

from reduction import (FAMILIES, ORDERS, POLICIES, SPANS, TINY_RULES, base_arrays, compare,
                       distance, exact_units, permutation, round_units,
                       run_policy, split)


def as_json(data):
    return json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n"


def seeds(span, seed, order):
    return span * 100003 + seed, span * 1000003 + seed * 7 + ORDERS.index(order)


def individual(values, blocks, budget, order, pseed, useed):
    vals = permutation(values, order, pseed)
    partition = split(vals, blocks, budget)
    ref = round_units(exact_units(vals))
    answers = compare(partition, budget, useed)
    return {"count": len(vals), "blocks": blocks, "budget": budget, "order": order,
            "shuffle_seed": pseed, "uniform_seed": useed, "reference": ref.hex(),
            "policies": {p: {"value": v.hex(), "selected": chosen,
                             "correct": v == ref, "ulp_steps": distance(v, ref)}
                         for p, (v, chosen) in answers.items()}}


def parse_values(path):
    raw = json.loads(path.read_text() if str(path) != "-" else sys.stdin.read())
    if not isinstance(raw, list) or any(type(n) not in (float, int) for n in raw):
        raise ValueError("输入必须为 JSON 数字数组")
    return [float(v) for v in raw]


def quantile(sorted_values, p):
    position = (len(sorted_values) - 1) * p
    low = int(position)
    return sorted_values[low] + (position-low) * (
        sorted_values[math.ceil(position)] - sorted_values[low])


def infer(diffs, replicates, count):
    # Each cluster stores the sum of eight paired differences (two families x four orders).
    result = {}
    for baseline in ("uniform", "mass"):
        strata = [diffs[baseline][span] for span in SPANS]
        scale = 100 / (len(strata)*count*8)
        mean = sum(map(sum, strata)) * scale
        rng = random.Random(312117)
        boot = sorted(sum(sum(rng.choices(values, k=count))
                          for values in strata) * scale for _ in range(replicates))
        result[baseline] = {"gain_pp": mean, "ci95_pp": [quantile(boot, 0.025),
                                                         quantile(boot, 0.975)]}
    if any(v["ci95_pp"][1] < 5 for v in result.values()):
        decision = "refuted"
    elif all(v["ci95_pp"][0] >= 5 for v in result.values()):
        decision = "supported"
    else:
        decision = "inconclusive"
    return result, decision


def measure(tiny_rule):
    vals = base_arrays(64, 0, tiny_rule)["concentrated"]
    blocks = split(vals, 32, 4)
    timings = {p: [] for p in POLICIES}
    rng = random.Random(721)
    for trial in range(8):
        policies = list(POLICIES)
        rng.shuffle(policies)
        for p in policies:
            start = time.perf_counter_ns()
            run_policy(blocks, p, 4, 56211)
            elapsed = (time.perf_counter_ns() - start) / 1000
            if trial:
                timings[p].append(elapsed)
    return {"platform": platform.platform(), "python": sys.version,
            "units": "microseconds per reduction", "case": "concentrated/64/0/original",
            "samples": timings, "median": {p: statistics.median(v) for p, v in timings.items()}}


def study(directory, count, reps, tiny_rule="below-floor"):
    if not 1 <= count <= 10000 or not 2 <= reps <= 100000:
        raise ValueError("种子数须在 1..10000，bootstrap 次数须在 2..100000")
    if directory.exists():
        raise ValueError("输出目录已存在，请选择新目录")
    directory.parent.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(dir=directory.parent, prefix=".sum-trial-"))
    try:
        run_schema(tmp, count, reps, tiny_rule)
        if directory.exists():
            raise ValueError("输出目录已被其他运行占用")
        os.rename(tmp, directory)
    finally:
        if tmp.exists():
            shutil.rmtree(tmp)


def run_schema(dest, count, reps, tiny_rule):
    hit_counts = {}
    diffs = {p: {s: [0]*count for s in SPANS} for p in ("mass", "uniform")}
    examples = {}
    zero_sign = {p: {"positive": 0, "negative": 0} for p in POLICIES}
    with (dest / "observations.csv.gz").open("wb") as stream:
        with gzip.GzipFile(filename="", mode="wb", fileobj=stream, mtime=0) as compressed:
            with io.TextIOWrapper(compressed, encoding="utf-8", newline="") as output:
                writer = csv.writer(output)
                writer.writerow(["family", "span", "seed", "order", "reference",
                                 *[k for p in POLICIES for k in
                                   (p+"_hex", p+"_steps")],
                                 "ratio_blocks", "mass_blocks", "uniform_blocks"])
                for span in SPANS:
                    for seed in range(count):
                        arrays = base_arrays(span, seed, tiny_rule)
                        for family, values in arrays.items():
                            ref = round_units(exact_units(values))
                            for order in ORDERS:
                                pseed, useed = seeds(span, seed, order)
                                partition = split(permutation(values, order, pseed), 32, 4)
                                results = compare(partition, 4, useed)
                                row = [family, span, seed, order, ref.hex()]
                                hits = {}
                                for p, (v, idx) in results.items():
                                    steps = distance(v, ref)
                                    row.extend((v.hex(), steps))
                                    hits[p] = int(v == ref)
                                    if v == 0.0:
                                        zero_sign[p]["negative" if math.copysign(1, v) < 0
                                                     else "positive"] += 1
                                for p in ("ratio", "mass", "uniform"):
                                    row.append(" ".join(map(str, results[p][1])))
                                writer.writerow(row)
                                key = f"{family}/{span}/{order}"
                                counts = hit_counts.setdefault(key, dict.fromkeys(POLICIES, 0))
                                for p in POLICIES:
                                    counts[p] += hits[p]
                                if family == "positive":
                                    continue
                                for p in diffs:
                                    diffs[p][span][seed] += hits["ratio"] - hits[p]
                                for p in ("mass", "uniform"):
                                    if hits[p] > hits["ratio"] and p not in examples:
                                        examples[p] = {"family": family, "span": span,
                                                       "seed": seed, "order": order,
                                                       "reference": ref.hex(),
                                                       "ratio": results["ratio"][0].hex(),
                                                       "baseline": results[p][0].hex()}
    intervals, decision = infer(diffs, reps, count)
    rates = {}
    for group in ["primary", "positive", *ORDERS]:
        keys = [k for k in hit_counts if
                (group == "positive" and k.startswith("positive/")) or
                (not k.startswith("positive/") and
                 (group == "primary" or k.endswith("/"+group)))]
        rates[group] = {p: sum(hit_counts[k][p] for k in keys)/(count*len(keys))
                        for p in POLICIES}
    summary = {"samples_per_span": count, "bootstrap_replicates": reps,
               "total_cases": len(hit_counts)*count, "primary_intervals": intervals,
               "preregistered_decision": decision, "correct_rounding_rate": rates,
               "hit_counts_by_family_span_order": hit_counts,
               "observed_result_zero_sign": zero_sign,
               "counterexamples": examples}
    (dest / "summary.json").write_text(as_json(summary))
    (dest / "timings.json").write_text(as_json(measure(tiny_rule)))
    (dest / "protocol.json").write_text(as_json({"tiny_rule": tiny_rule, "samples_per_span": count,
                                                 "bootstrap_replicates": reps}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    study_cmd = sub.add_parser("study", help="运行注册试验，输出新目录")
    study_cmd.add_argument("--out", required=True, type=Path)
    study_cmd.add_argument("--samples", type=int, default=64)
    study_cmd.add_argument("--bootstrap", type=int, default=2000)
    case_cmd = sub.add_parser("case", help="还原一个已生成案例")
    case_cmd.add_argument("--family", choices=FAMILIES, required=True)
    case_cmd.add_argument("--span", type=int, choices=SPANS, required=True)
    case_cmd.add_argument("--seed", type=int, required=True)
    case_cmd.add_argument("--order", choices=ORDERS, default="original")
    for cmd in (case_cmd, study_cmd):
        cmd.add_argument("--tiny-rule", choices=TINY_RULES, default="below-floor",
                         help="below-floor 重现 V1；relative-20 按普通抽样再右移 20 位")
    custom = sub.add_parser("input", help="分析自定义 JSON 数组，路径 - 表示标准输入")
    custom.add_argument("path", type=Path)
    custom.add_argument("--blocks", type=int, default=32)
    custom.add_argument("--budget", type=int, default=4)
    custom.add_argument("--seed", type=int, default=0)
    custom.add_argument("--order", choices=ORDERS, default="original")
    args = parser.parse_args()
    try:
        if args.command == "study":
            study(args.out, args.samples, args.bootstrap, args.tiny_rule)
            print(args.out / "summary.json")
            return
        if args.command == "case":
            vals = base_arrays(args.span, args.seed, args.tiny_rule)[args.family]
            result = individual(vals, 32, 4, args.order, *seeds(args.span, args.seed, args.order))
            result["tiny_rule"] = args.tiny_rule
        else:
            result = individual(parse_values(args.path), args.blocks, args.budget,
                                args.order, args.seed, args.seed)
        print(as_json(result), end="")
    except (ValueError, OSError, OverflowError) as exc:
        parser.exit(2, f"输入或运行错误：{exc}\n")


if __name__ == "__main__":
    main()

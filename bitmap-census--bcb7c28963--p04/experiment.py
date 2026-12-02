"""Run the paired threshold experiment offline and retain every observation."""
import argparse
import csv
import json
import platform
import random
from pathlib import Path
from statistics import median
from time import perf_counter_ns

from census import Index, WIDTH, encode, intersection

THRESHOLDS = (256, 1024, 4096, 8192)
CONFIGS = [("hybrid", t) for t in THRESHOLDS] + [("array", 0), ("bitset", 0)]
SHAPES = ("scattered", "runs")
SEEDS = (17, 43, 89, 131, 223)
DENSITIES = (128, 2048, 6144, 12288)


def sample(rng, n, shape):
    if shape == "scattered":
        return set(rng.sample(range(WIDTH), n))
    # Distinct 64-ID cells give exact cardinality without a rejection loop.
    cells = rng.sample(range(WIDTH//64), (n + 63)//64)
    return {cell*64 + j for i, cell in enumerate(cells) for j in range(min(64, n - 64*i))}


def datasets(seed, shape, scope):
    rng = random.Random(seed)
    sizes = (2048,)*4 if scope == "medium" else DENSITIES
    return [sample(rng, n, shape) for n in sizes]


def flatten(groups):
    return {k*WIDTH + x for k, group in enumerate(groups) for x in group}


def workload(left, seed, shape, family):
    rng = random.Random(100000 + seed)
    if family == "needle":
        return flatten([sample(rng, 16, "scattered") for group in left])
    return flatten([sample(rng, len(group), shape) for group in left])


def write_table(path, rows):
    with path.open("w", newline="", encoding="utf8") as out:
        writer = csv.DictWriter(out, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def experiment(out, repeats):
    if repeats < 1:
        raise ValueError("repeats must be positive")
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    timings = []
    universe = WIDTH*4
    for seed in SEEDS:
        for scope in ("medium", "mixed"):
            for shape in SHAPES:
                source_groups = datasets(seed, shape, scope)
                source = flatten(source_groups)
                for family in ("needle", "peer"):
                    query = workload(source_groups, seed, shape, family)
                    truth = len(source & query)
                    configs = CONFIGS.copy()
                    random.Random(seed + len(rows)).shuffle(configs)
                    for layout, t in configs:
                        left = Index(encode(source, universe, layout, t))
                        right = Index(encode(query, universe, layout, t))
                        left.validate()
                        right.validate()
                        count, work = intersection(left, right)
                        if count != truth:
                            raise RuntimeError(f"oracle mismatch: {seed}, {scope}, {shape}, {family}, {layout}, {t}")
                        samples = []
                        for _ in range(repeats):
                            start = perf_counter_ns()
                            intersection(left, right)
                            samples.append(perf_counter_ns() - start)
                        timings.extend(dict(seed=seed, scope=scope, shape=shape, query=family,
                                            layout=layout, threshold=t, trial=i, query_ns=elapsed)
                                       for i, elapsed in enumerate(samples, 1))
                        rows.append(dict(seed=seed, scope=scope, shape=shape, query=family,
                                         layout=layout, threshold=t, index_ids=len(source), query_ids=len(query),
                                         index_bytes=len(left.data), query_bytes=len(right.data), cardinality=count,
                                         oracle=truth, **work.metrics(), median_query_ns=int(median(samples))))
    write_table(out/"samples.csv", rows)
    write_table(out/"timings.csv", timings)
    focus = [r for r in rows if r["scope"] == "medium" and r["layout"] == "hybrid"]
    outcomes = []
    for seed in SEEDS:
        chosen = [r for r in focus if r["seed"] == seed and r["shape"] == "scattered" and r["query"] == "needle"]
        a, b = (next(r for r in chosen if r["threshold"] == t) for t in (1024, 4096))
        outcomes.append(dict(seed=seed, work_1024=a["payload_bytes"], work_4096=b["payload_bytes"],
                             reduction=round(1 - a["payload_bytes"]/b["payload_bytes"], 6),
                             index_1024=a["index_bytes"], index_4096=b["index_bytes"]))
    write_table(out/"primary.csv", outcomes)
    wins = []
    for seed in SEEDS:
        for scope in ("medium", "mixed"):
            for shape in SHAPES:
                for family in ("needle", "peer"):
                    group = [r for r in rows if (r["seed"], r["scope"], r["shape"], r["query"], r["layout"]) ==
                             (seed, scope, shape, family, "hybrid")]
                    best = min(r["payload_bytes"] for r in group)
                    thresholds = sorted(r["threshold"] for r in group if r["payload_bytes"] == best)
                    wins.append(dict(seed=seed, scope=scope, shape=shape, query=family, min_payload_bytes=best,
                                     tied_minimizers="|".join(map(str, thresholds))))
    write_table(out/"thresholds.csv", wins)
    reduction = median(r["reduction"] for r in outcomes)
    bigger = all(r["index_1024"] > r["index_4096"] for r in outcomes)
    report = dict(python=platform.python_version(), platform=platform.platform(), repeats=repeats,
                  seeds=SEEDS, thresholds=THRESHOLDS, universe=universe, observations=len(rows),
                  verified_counts=sum(r["cardinality"] == r["oracle"] for r in rows),
                  primary_median_work_reduction=reduction, larger_index_all_seeds=bigger,
                  primary_supported=reduction >= 0.25 and bigger)
    (out/"summary.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--repeats", type=int, default=5)
    args = ap.parse_args()
    print(json.dumps(experiment(args.out, args.repeats), indent=2))

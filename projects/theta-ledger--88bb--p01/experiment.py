"""Seed-paired, finite-population sketch experiment. Run --help for the CLI."""
import argparse
import csv
import math
import platform
import random
import time
from collections import defaultdict
from pathlib import Path

import numpy as np

from theta import Plan, build, exact, ids, similarity

# Union size, shared count, left-only count. The two balance controls have identical
# intersection and union IDs, giving a deterministic paired invariance check.
CASES = {
    "both_empty": (0, 0, 0),
    "one_empty": (12, 0, 12),
    "disjoint": (96, 0, 48),
    "identical": (96, 96, 0),
    "small": (12, 4, 4),
    "primary": (96, 32, 32),
    "large_balanced": (768, 16, 376),
    "large_skewed": (768, 16, 0),
    "high_overlap": (96, 80, 8),
    "one_shared": (768, 1, 383),
}
METHODS = ("bottom", "minhash")
FIELDS = "case,k,trial,seed,method,a,b,union,intersection,truth,estimate,bytes_a,bytes_b,build_ns,query_ns".split(",")


def sets(n, c, left_only):
    a = ids(range(c + left_only))
    b = ids([*range(c), *range(c + left_only, n)])
    return a, b


def model(n, c, k, method):
    if n == 0:
        return 0., 0.
    p = c / n
    if method == "minhash":
        return math.sqrt(p * (1-p) / k), (1-p)**k
    m = min(k, n)
    variance = 0 if n == 1 else p * (1-p) / m * (n-m) / (n-1)
    miss = math.comb(n-c, m) / math.comb(n, m)
    return math.sqrt(variance), miss


def run(out, trials, base):
    groups = defaultdict(list)
    seed_generator = random.Random(base)
    seeds = [seed_generator.getrandbits(64) for _ in range(trials)]
    with (out / "trials.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, FIELDS)
        writer.writeheader()
        for name, params in CASES.items():
            a, b = sets(*params)
            truth = exact(a, b)
            n, c = len(np.union1d(a, b)), len(np.intersect1d(a, b))
            for k in (16, 64, 128):
                for trial, seed in enumerate(seeds):
                    plan = Plan(k, seed)
                    # Alternate timing order to limit first-method effects.
                    for method in METHODS[::1 if trial % 2 == 0 else -1]:
                        start = time.perf_counter_ns()
                        left, right = build(a, plan, method), build(b, plan, method)
                        built = time.perf_counter_ns()
                        estimate = similarity(left, right)
                        end = time.perf_counter_ns()
                        row = dict(zip(FIELDS, [name, k, trial, seed, method, len(a), len(b),
                            n, c, truth, estimate, left.ranks.nbytes, right.ranks.nbytes,
                            built-start, end-built], strict=True))
                        writer.writerow(row)
                        groups[name,k,method].append(row)
    return groups


def summarize(groups):
    for (name, k, method), rows in groups.items():
        r = rows[0]
        estimates = np.array([v["estimate"] for v in rows])
        errors = estimates - r["truth"]
        ideal, pzero = model(r["union"], r["intersection"], k, method)
        yield dict(case=name, k=k, method=method, trials=len(rows), truth=r["truth"],
            bias=np.mean(errors), sd=np.std(estimates, ddof=1), rmse=np.sqrt(np.mean(errors**2)),
            ideal_rmse=ideal, p95_abs=np.percentile(abs(errors), 95),
            zero_rate=np.mean(estimates == 0), ideal_zero_rate=pzero,
            build_median_us=np.median([v["build_ns"] for v in rows])/1000,
            query_median_us=np.median([v["query_ns"] for v in rows])/1000)


def primary_ci(groups):
    """Paired seed bootstrap of the primary RMSE ratio, preserving seed order."""
    a, b = [np.array([(r["estimate"] - r["truth"])**2 for r in groups["primary",64,m]])
            for m in METHODS]
    rng = np.random.default_rng(91457)
    ratios = []
    for _ in range(2000):
        index = rng.integers(0, a.size, a.size)
        denominator = np.mean(b[index])
        if denominator:
            ratios.append(np.sqrt(np.mean(a[index]) / denominator))
    return np.percentile(ratios, [2.5, 97.5]).tolist() if ratios else None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--trials", type=int, default=384)
    parser.add_argument("--seed", type=int, default=467573)
    args = parser.parse_args()
    if args.trials < 2:
        parser.error("--trials must be at least 2")
    args.out.mkdir(exist_ok=True, parents=True)
    groups = run(args.out, args.trials, args.seed)
    summary = list(summarize(groups))
    with (args.out / "summary.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, summary[0])
        writer.writeheader()
        writer.writerows(summary)
    primary = {r["method"]: r for r in summary if r["case"] == "primary" and r["k"] == 64}
    bh, mh = [primary[m]["rmse"] for m in METHODS]
    ratio = bh / mh if mh else float("nan")
    discrepancies = sum(x["estimate"] != y["estimate"] for k in (16,64,128) for m in METHODS
        for x, y in zip(groups["large_balanced",k,m], groups["large_skewed",k,m], strict=True))
    print(f"Python {platform.python_version()}, numpy {np.__version__}, {platform.machine()}")
    print(f"base_seed={args.seed}, trials_per_cell={args.trials}, rows={sum(map(len,groups.values()))}")
    print(f"RMSE primary: bottom={bh:.6f}, minhash={mh:.6f}, ratio={ratio:.6f}, threshold=0.75")
    print(f"paired seed bootstrap 95% interval for ratio: {primary_ci(groups)}")
    print(f"balance-control disagreements: {discrepancies}")


if __name__ == "__main__":
    main()

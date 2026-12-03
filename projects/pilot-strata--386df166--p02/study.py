#!/usr/bin/env python3
"""Finite-population two-wave sampling, using Python's standard library."""
import argparse
import csv
import heapq
import itertools
import json
import math
import random
import statistics
import sys
from dataclasses import dataclass


@dataclass(frozen=True)
class Stratum:
    size: int
    high_count: int
    low: float
    high: float

    def total(self):
        return self.size * self.low + self.high_count * (self.high - self.low)

    def variance(self):
        return binary_variance(self.size, self.high_count, self.high - self.low)


def binary_variance(size, hits, gap):
    if size <= 1:
        return 0.0
    return gap ** 2 * hits * (size - hits) / (size * (size - 1))


def population(case):
    sds = {"equal": [1, 1, 1, 1], "unequal": [8, 3, 1, 0.7], "spike": [1, 1, 1, 6]}[case]
    rows = []
    for h, (n, sd) in enumerate(zip([80, 120, 160, 200], sds)):
        k = 2 if case == "spike" and h == 3 else n // 2
        gap = sd / math.sqrt(binary_variance(n, k, 1))
        rows.append(Stratum(n, k, float(h), h + gap))
    return rows


def allocate(capacities, variances, budget):
    """Minimize sum(capacity^2 * variance / m) with 1 <= m <= capacity."""
    if not len(capacities) <= budget <= sum(capacities) or min(capacities) < 1:
        raise ValueError("预算无法在每个非空层至少抽一人后用完")
    weights = [n * n * v for n, v in zip(capacities, variances)]
    counts = [1] * len(capacities)
    # Resolve equal gains by the size design, including all-zero residual strata.
    heap = [(-w / 2, -capacities[h] ** 2 / 2, h)
            for h, w in enumerate(weights) if capacities[h] > 1]
    heapq.heapify(heap)
    for _ in range(budget - len(counts)):
        _, _, h = heapq.heappop(heap)
        counts[h] += 1
        m = counts[h]
        if m < capacities[h]:
            denom = m * (m + 1)
            heapq.heappush(heap, (-weights[h] / denom, -capacities[h] ** 2 / denom, h))
    return counts


def risk(sizes, variances, counts, total_size):
    return sum(n * (n - m) * v / m for n, v, m in zip(sizes, variances, counts)) / total_size ** 2


def wave_design(rows, budget, pilot):
    sizes = [r.size for r in rows]
    residual = [n - pilot for n in sizes]
    if pilot < 2 or min(residual) < 1:
        raise ValueError("先导每层至少 2 人，并须给每层留下至少 1 人")
    left = budget - len(rows) * pilot
    unit_var = [1] * len(rows)
    fixed = {"size": allocate(sizes, unit_var, budget),
             "oracle": allocate(sizes, [r.variance() for r in rows], budget)}
    paid_size = allocate(residual, unit_var, left)
    return residual, left, fixed, paid_size


def learned_allocations(rows, pilot, hits, residual, left):
    observed = [binary_variance(pilot, k, r.high - r.low) for r, k in zip(rows, hits)]
    pooled = statistics.fmean(observed)
    square = statistics.fmean(v * v for v in observed)
    dispersion = statistics.fmean((v - pooled) ** 2 for v in observed) / square if square else 0.0
    strength = 2 / (2 + (pilot - 1) * dispersion)
    shrunk = [(1 - strength) * v + strength * pooled for v in observed]
    return {"pilot_neyman": allocate(residual, observed, left),
            "shrink": allocate(residual, shrunk, left)}


def pilot_outcomes(r, p):
    denom = math.comb(r.size, p)
    return [(k, math.comb(r.high_count, k) * math.comb(r.size - r.high_count, p - k) / denom)
            for k in range(max(0, p - (r.size - r.high_count)), min(p, r.high_count) + 1)]


METHODS = ("size", "oracle", "paid_size", "pilot_neyman", "shrink")


def integrate(rows, budget, p):
    sizes = [r.size for r in rows]
    variances = [r.variance() for r in rows]
    total_size = sum(sizes)
    residual, left, fixed, paid_size = wave_design(rows, budget, p)
    mse = {method: risk(sizes, variances, counts, total_size) for method, counts in fixed.items()}
    mse.update(dict.fromkeys(METHODS[2:], 0.0))
    groups = {event: {m: [0.0, 0.0, 0.0] for m in METHODS[2:]} for event in ("miss", "hit")}
    mass = 0.0
    for combination in itertools.product(*(pilot_outcomes(r, p) for r in rows)):
        hits, probabilities = zip(*combination)
        probability = math.prod(probabilities)
        v = [binary_variance(n, r.high_count - k, r.high - r.low)
             for n, r, k in zip(residual, rows, hits)]
        allocations = learned_allocations(rows, p, hits, residual, left)
        allocations["paid_size"] = paid_size
        for method, counts in allocations.items():
            weighted = probability * risk(residual, v, counts, total_size)
            mse[method] += weighted
            group = groups["hit" if hits[-1] else "miss"][method]
            group[0] += probability
            group[1] += weighted
            group[2] += probability * counts[-1]
        mass += probability
    if not math.isclose(mass, 1.0, abs_tol=1e-10):
        raise ArithmeticError(f"超几何概率积分失败，概率和为 {mass}")
    return mse, groups


def exact(rows, budget, p):
    return integrate(rows, budget, p)[0]


def breakdown(rows, budget, p):
    """Group risk by whether a pilot contains a high-value unit in the last stratum."""
    _, groups = integrate(rows, budget, p)
    for event, methods in groups.items():
        for method, (mass, weighted, count) in methods.items():
            yield {"last_pilot": event, "method": method, "probability": mass,
                   "mse_given_event": weighted / mass if mass else "",
                   "mean_followup_in_last": count / mass if mass else "",
                   "contribution_to_mse": weighted}


def simulate(rows, budget, p, repetitions, seed):
    rng = random.Random(seed)
    residual, left, fixed, paid_size = wave_design(rows, budget, p)
    total_size = sum(r.size for r in rows)
    truth = sum(r.total() for r in rows) / total_size
    errors = {m: [] for m in METHODS}
    for _ in range(repetitions):
        prefixes = []
        for r in rows:
            high = [1] * r.high_count + [0] * (r.size - r.high_count)
            rng.shuffle(high)
            prefixes.append([0, *itertools.accumulate(high)])
        pilot_hits = [prefix[p] for prefix in prefixes]
        learned = learned_allocations(rows, p, pilot_hits, residual, left)
        for method, counts in {**fixed, "paid_size": paid_size, **learned}.items():
            start = 0 if method in fixed else p
            estimate = 0.0
            for r, prefix, m in zip(rows, prefixes, counts):
                known_hits = prefix[start]
                estimated_hits = known_hits + (r.size - start) * (prefix[start + m] - known_hits) / m
                estimate += r.size * r.low + (r.high - r.low) * estimated_hits
            errors[method].append(estimate / total_size - truth)
    for method in METHODS:
        err = errors[method]
        diff = [e * e - b * b for e, b in zip(err, errors["size"])]
        yield {"method": method, "bias": statistics.fmean(err), "mse": statistics.fmean(e * e for e in err),
               "delta_mse_vs_size": statistics.fmean(diff), "paired_mcse": statistics.stdev(diff) / math.sqrt(repetitions)}


def read_population(path):
    with open(path, encoding="utf-8") as handle:
        raw = json.load(handle)
    if not isinstance(raw, dict) or not isinstance(raw.get("strata"), list):
        raise ValueError("总体 JSON 应包含 strata 数组")
    rows = [Stratum(**item) for item in raw["strata"]]
    if not rows:
        raise ValueError("总体须有至少一个层")
    for r in rows:
        if type(r.size) is not int or type(r.high_count) is not int or not 0 <= r.high_count <= r.size or r.size <= 0:
            raise ValueError("size 须为正整数，high_count 须为 0 到 size 之间的整数")
        if not all(type(v) in (int, float) and math.isfinite(v) for v in (r.low, r.high)):
            raise ValueError("low 和 high 须为有限数值")
    return rows


def write_csv(records):
    records = iter(records)
    first = next(records)
    writer = csv.DictWriter(sys.stdout, fieldnames=list(first), lineterminator="\n")
    writer.writeheader()
    writer.writerows(itertools.chain([first], records))


def exact_records(case, rows, budget, p):
    risks = exact(rows, budget, p)
    truth = sum(r.total() for r in rows) / sum(r.size for r in rows)
    for m, mse in risks.items():
        yield {"population": case, "budget": budget, "pilot_per_layer": p if m not in ("size", "oracle") else 0,
               "design_p": p, "method": m, "truth": truth, "exact_mse": mse,
               "mse_ratio_to_size": mse / risks["size"] if risks["size"] else ""}


def main():
    parser = argparse.ArgumentParser(description="分层抽样先导预算实验。输出 CSV，全部金额按抽取一个单位的成本计。")
    parser.add_argument("action", choices=["case", "sweep", "simulate", "breakdown"], nargs="?", default="case")
    sources = parser.add_mutually_exclusive_group()
    sources.add_argument("--scenario", choices=["equal", "unequal", "spike"], default="spike")
    sources.add_argument("--population", help="自定双点有限总体的 JSON 文件")
    parser.add_argument("--budget", type=int, default=64)
    parser.add_argument("--pilot", type=int, default=4, help="每层先导样本量")
    parser.add_argument("--reps", type=int, default=2000)
    parser.add_argument("--seed", type=int, default=20261202)
    args = parser.parse_args()
    try:
        if args.action == "sweep":
            if args.population:
                parser.error("sweep 使用预登记的三个总体；自定义总体请用 case 或 simulate")
            write_csv(record for case, b, p in itertools.product(("equal", "unequal", "spike"), (64, 128), (2, 4, 8))
                      for record in exact_records(case, population(case), b, p))
            return
        rows = read_population(args.population) if args.population else population(args.scenario)
        if args.action == "case":
            write_csv(exact_records(args.population or args.scenario, rows, args.budget, args.pilot))
        elif args.action == "breakdown":
            write_csv(breakdown(rows, args.budget, args.pilot))
        else:
            if args.reps < 2:
                parser.error("配对误差标准误至少需两次重复")
            write_csv(simulate(rows, args.budget, args.pilot, args.reps, args.seed))
    except (ValueError, OSError, TypeError) as err:
        parser.error(str(err))


if __name__ == "__main__":
    main()

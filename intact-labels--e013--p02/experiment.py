"""Exact randomization distributions for eight balanced, equal-sized clusters."""
import argparse
import csv
import hashlib
import itertools
import json
import math
from pathlib import Path
from statistics import NormalDist

import numpy as np

THRESHOLDS = {"matched": (2, 70), "nominal": (1, 20)}
Z95 = NormalDist().inv_cdf(0.975)


def design(n):
    groups = list(itertools.combinations(range(n), n // 2))
    signs = np.full((len(groups), n), -1.0)
    for row, group in enumerate(groups):
        signs[row, list(group)] = 1.0
    return signs / (n // 2)


def distributions(y, clusters, people):
    # Convert each trial to comparable units before ranking. Power-of-two scaling
    # preserves the significand, and a reference inside the range removes offsets.
    peak = np.max(np.abs(y), axis=(1, 2))
    exponent = np.frexp(peak)[1]
    scaled = np.ldexp(y, -exponent[:, None, None])
    low = scaled.min(axis=(1, 2))
    high = scaled.max(axis=(1, 2))
    reference = np.clip(0., low, high)
    centered = scaled - reference[:, None, None]
    cluster_stats = centered.mean(axis=2) @ clusters.T
    person_stats = centered.reshape(len(y), -1) @ people.T
    # At most 16 signed terms; keep numerically equal permutation sums tied.
    tolerance = 16 * np.finfo(float).eps * (high - low)
    return cluster_stats, person_stats, tolerance, exponent


def count_tails(y, draw, clusters, people):
    cluster_stats, person_stats, tolerance, exponent = distributions(y, clusters, people)
    observed = cluster_stats[np.arange(len(y)), draw]
    cutoff = (np.abs(observed) - tolerance)[:, None]
    cluster_tail = (np.abs(cluster_stats) >= cutoff).sum(axis=1)
    person_tail = (np.abs(person_stats) >= cutoff).sum(axis=1)
    return np.ldexp(observed, exponent), cluster_tail, person_tail


def values_for(rho, repetitions, seed):
    key = int.from_bytes(hashlib.sha256(str(float(rho)).encode()).digest()[:8], "big")
    cluster_seed, individual_seed, draw_seed = np.random.SeedSequence([seed, key]).spawn(3)
    common = np.random.default_rng(cluster_seed).standard_normal((repetitions, 8, 1))
    personal = np.random.default_rng(individual_seed).standard_normal((repetitions, 8, 2))
    y = math.sqrt(rho) * common + math.sqrt(1 - rho) * personal
    draws = np.random.default_rng(draw_seed).integers(70, size=repetitions)
    return y, draws


def wilson(k, n):
    p = k / n
    center = (p + Z95**2 / (2*n)) / (1 + Z95**2/n)
    radius = Z95 * math.sqrt(p*(1-p)/n + Z95**2/(4*n*n)) / (1 + Z95**2/n)
    return [max(0., center-radius), min(1., center+radius)]


def rates(cluster_tail, person_tail, alpha):
    numerator, denominator = alpha
    cluster_reject = cluster_tail * denominator <= numerator * 70
    person_reject = person_tail * denominator <= numerator * 12870
    difference = person_reject.astype(int) - cluster_reject.astype(int)
    n = len(difference)
    result = {}
    for key, flags in (("cluster", cluster_reject), ("person", person_reject)):
        count = int(flags.sum())
        result[key] = {"count": count, "rate": count/n, "ci95": wilson(count, n)}
    mean = float(np.mean(difference))
    radius = Z95 * float(np.std(difference, ddof=1)) / math.sqrt(n)
    result["paired_difference"] = {
        "estimate": mean, "ci95": [mean-radius, mean+radius],
        "only_person": int((difference == 1).sum()), "only_cluster": int((difference == -1).sum())}
    return result


def simulate(target, rhos, repetitions, seed):
    target.mkdir(parents=True, exist_ok=True)
    clusters, people = design(8), design(16)
    observations = []
    meta = {"seed": seed, "repetitions": repetitions, "rhos": rhos, "numpy": np.__version__,
            "cluster_assignments": len(clusters), "person_assignments": len(people),
            "thresholds": THRESHOLDS, "strata": []}
    with (target / "trials.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["rho", "rep", "assignment_index", "observed_difference", "cluster_tail", "person_tail"])
        for rho in rhos:
            y, draws = values_for(rho, repetitions, seed)
            observations.append(y)
            counts = []
            for start in range(0, repetitions, 96):
                batch = slice(start, start+96)
                obs, cluster_tail, person_tail = count_tails(y[batch], draws[batch], clusters, people)
                if np.any(cluster_tail % 2) or np.any(person_tail % 2):
                    raise ArithmeticError("Complement pairs split in a tail count.")
                counts.append((cluster_tail, person_tail))
                for i, (draw, stat, ct, pt) in enumerate(zip(draws[batch], obs, cluster_tail, person_tail), start):
                    writer.writerow([rho, i, draw, float(stat), ct, pt])
            ct, pt = (np.concatenate(values) for values in zip(*counts))
            meta["strata"].append({"rho": rho, **{name: rates(ct, pt, threshold)
                                  for name, threshold in THRESHOLDS.items()}})
    np.savez_compressed(target / "outcomes.npz", rhos=rhos, y=np.array(observations))
    (target / "summary.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(f"Wrote {len(rhos)*repetitions} trials and exact tails to {target}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rho", type=float, nargs="+", default=[0., .3, .7])
    parser.add_argument("--reps", type=int, default=5000)
    parser.add_argument("--seed", type=int, default=2026120202)
    parser.add_argument("--out", type=Path, default=Path("evidence/v1"))
    args = parser.parse_args()
    if not all(0 <= r <= 1 for r in args.rho) or len(set(args.rho)) != len(args.rho):
        parser.error("Each rho must be unique and between 0 and 1.")
    if args.seed < 0 or args.reps < 2:
        parser.error("--seed must be nonnegative and --reps at least 2.")
    simulate(args.out, args.rho, args.reps, args.seed)


if __name__ == "__main__":
    main()

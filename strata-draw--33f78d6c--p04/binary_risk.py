"""Exact two-stage finite-population binary risk and simulation checks for Strata Draw."""
import argparse
import csv
import gzip
import itertools
import math
import random
import statistics as stats
from fractions import Fraction
from pathlib import Path

from strata_draw import PILOT, SIZES, allocate, gzip_csv, pilot_draw, readme_csv


def count_law(size, successes, pilot):
    denominator = math.comb(size, pilot)
    for hits in range(max(0, pilot - size + successes), min(pilot, successes) + 1):
        ways = math.comb(successes, hits) * math.comb(size - successes, pilot - hits)
        yield hits, Fraction(ways, denominator)


def binary_variance(size, successes):
    return Fraction(successes * (size - successes), size * (size - 1)) if size > 1 else Fraction(0)


def exact_states(sizes, successes, budget, pilot=PILOT):
    """Sum over pilot-hit vectors, integrating over the unsampled frame analytically."""
    if pilot < 2 or len(sizes) != len(successes) or any(size <= pilot for size in sizes):
        raise ValueError("each stratum needs at least two pilots and one main observation")
    if any(not 0 <= k <= n for n, k in zip(sizes, successes)):
        raise ValueError("event counts outside stratum capacity")
    total = sum(sizes)
    baseline = (Fraction(1, budget) - Fraction(1, total)) * binary_variance(total, sum(successes))
    if not baseline:
        raise ValueError("relative risks require positive SRS variance")
    sizes_left = [n - pilot for n in sizes]
    main_budget = budget - len(sizes) * pilot
    proportional = allocate(sizes_left, [1] * len(sizes), main_budget)
    laws = [count_law(n, k, pilot) for n, k in zip(sizes, successes)]
    for state in itertools.product(*laws):
        hits, probs = zip(*state)
        probability = math.prod(probs)
        spreads = [math.sqrt(k * (pilot - k) / (pilot * (pilot - 1))) for k in hits]
        allocation = allocate(sizes_left, spreads, main_budget) if any(spreads) else proportional
        def conditional_ratio(ns):
            risk = Fraction(0)
            for size, k, j, m in zip(sizes_left, successes, hits, ns):
                risk += (Fraction(size, total)**2 * (Fraction(1, m) - Fraction(1, size))
                         * binary_variance(size, k - j))
            return risk / baseline
        yield (hits, probability, allocation, conditional_ratio(allocation),
               conditional_ratio(proportional), any(s == 0 for s in spreads))


def clopper_pearson(k, n):
    """Invert equal-tail binomial tests at 95%, evaluated on a log scale."""
    if not 0 <= k <= n or n < 1:
        raise ValueError("invalid binomial count")
    def lower(hits):
        if hits == 0:
            return 0.0
        log_binom = [math.lgamma(n+1) - math.lgamma(j+1) - math.lgamma(n-j+1)
                     for j in range(hits, n+1)]
        lo, hi = 0.0, 1.0
        for _ in range(55):
            p = (lo + hi) / 2
            a, b = math.log(p), math.log1p(-p)
            tail = math.fsum(math.exp(c + j*a + (n-j)*b)
                             for j, c in enumerate(log_binom, start=hits))
            if tail < 0.025:
                lo = p
            else:
                hi = p
        return (lo + hi) / 2
    return lower(k), 1 - lower(n-k)


def summarize_states(states):
    states = list(states)
    mass = sum(p for _, p, *_ in states)
    if mass != 1:
        raise ArithmeticError("pilot probability mass is incomplete")
    adaptive = sum(p*risk for _, p, _, risk, _, _ in states)
    paid_proportional = sum(p*risk for _, p, _, _, risk, _ in states)
    missed = sum(p for hits, p, *_ in states if sum(hits) == 0)
    zero_prob = sum(p for _, p, _, _, _, zero in states if zero)
    zero_risk = sum(p*risk for _, p, _, risk, _, zero in states if zero)
    return adaptive, paid_proportional, missed, zero_prob, zero_risk


def analyze(experiment, out, homogeneous_reps):
    out.mkdir(parents=True, exist_ok=True)
    with (experiment / "census.csv").open() as f:
        census = list(csv.DictReader(f))
    with (experiment / "summary.csv").open() as f:
        pilot_stats = {(r["labels"], int(r["budget"])): r for r in csv.DictReader(f)
                       if r["outcome"] == "rare" and r["method"] == "pilot"}
    misses = {key: [] for key in pilot_stats}
    with gzip.open(experiment / "draws.csv.gz", "rt", newline="") as f:
        for r in csv.DictReader(f):
            if r["outcome"] == "rare" and r["method"] == "pilot":
                misses[r["labels"], int(r["budget"])].append(int(r["pilot_events"]) == 0)

    cases = []
    for label, budget in pilot_stats:
        sizes = [sum(int(r[label]) == h for r in census) for h in range(len(SIZES))]
        events = [sum(int(r["rare"]) for r in census if int(r[label]) == h) for h in range(len(SIZES))]
        cases.append((label, budget, sizes, events))
    cases.append(("homogeneous", 48, list(SIZES), [n // 2 for n in SIZES]))
    rows, intervals = [], []
    with gzip_csv(out / "states.csv.gz") as state_file:
        state_file.writerow(("case", "budget", "pilot_hits", "probability_fraction", "main_alloc",
                             "conditional_risk_ratio_fraction", "paid_proportional_ratio_fraction"))
        for label, budget, sizes, events in cases:
            states = list(exact_states(sizes, events, budget))
            adaptive, paid, miss, zero, risk_zero = summarize_states(states)
            for hits, p, alloc, risk, prop, _ in states:
                state_file.writerow((label, budget, "/".join(map(str, hits)), str(p),
                                     "/".join(map(str, alloc)), str(risk), str(prop)))
            if label == "homogeneous":
                # ±1 recoding retains the binary risk ratio. Use the reviewer's exact trial stream.
                groups = [[-1., 1.] * (n // 2) for n in sizes]
                y = [v for g in groups for v in g]
                srs = (1 / budget - 1 / len(y)) * stats.variance(y)
                rng = random.Random(16384)
                ratios = []
                with gzip_csv(out / "homogeneous-draws.csv.gz") as raw:
                    raw.writerow(("rep", "estimate", "squared_error_over_srs", "main_alloc"))
                    for rep in range(homogeneous_reps):
                        estimate, ns, _, _ = pilot_draw(groups, budget, rng)
                        ratio = estimate**2 / srs
                        ratios.append(ratio)
                        raw.writerow((rep, estimate, ratio, "/".join(map(str, ns))))
                mc = stats.fmean(ratios)
                se = stats.stdev(ratios) / math.sqrt(len(ratios))
                lower, upper = max(0, mc-1.96*se), mc+1.96*se
            else:
                key = label, budget
                r = pilot_stats[key]
                mc, lower, upper = map(float, (r["ratio"], r["ratio_lo95"], r["ratio_hi95"]))
                k, n = sum(misses[key]), len(misses[key])
                lo, hi = clopper_pearson(k, n)
                intervals.append((label, budget, k, n, k/n, lo, hi, float(miss),
                                  lo > 0.75 if label == "clean" else ""))
            known_prop = allocate(sizes, [1] * len(sizes), budget)
            srs_risk = (Fraction(1, budget) - Fraction(1, sum(sizes))) * binary_variance(sum(sizes), sum(events))
            fixed_ratio = sum(Fraction(n, sum(sizes))**2 * (Fraction(1, m) - Fraction(1, n)) * binary_variance(n, k)
                              for n, m, k in zip(sizes, known_prop, events)) / srs_risk
            rows.append((label, budget, "/".join(map(str, events)), len(states), float(adaptive),
                         float(paid), float(fixed_ratio), float(zero), float(risk_zero / adaptive),
                         mc, lower, upper, lower <= float(adaptive) <= upper))
    readme_csv(out / "binary_risk.csv", ("case", "budget", "events", "pilot_states", "exact_adaptive_ratio",
               "exact_paid_proportional_ratio", "exact_fixed_proportional_ratio", "any_zero_sd_probability",
               "share_of_risk_from_zero_sd_states", "mc_ratio", "mc_lo95", "mc_hi95", "mc_interval_contains_exact"), rows)
    readme_csv(out / "miss_intervals.csv", ("labels", "budget", "misses", "reps", "miss_rate",
               "cp_lo95", "cp_hi95", "exact_miss_probability", "clean_h3_lower_gt_threshold"), intervals)
    print(f"{len(rows)} binary risk comparisons and {len(intervals)} exact binomial intervals in {out}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--experiment", type=Path, default=Path("evidence/main"))
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--homogeneous-reps", type=int, default=5000)
    args = parser.parse_args()
    if args.homogeneous_reps < 2:
        parser.error("at least two homogeneous replications required")
    analyze(args.experiment, args.out, args.homogeneous_reps)

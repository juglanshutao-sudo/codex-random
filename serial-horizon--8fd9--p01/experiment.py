"""Count or sample observable maxima under explicitly defined observation frames."""
import csv
import random
from collections import Counter
from fractions import Fraction
from math import comb, sqrt
from pathlib import Path

from horizon import estimate, upper_bound

FRAMES = {
    "uniform": (list(range(1, 101)), 100),
    "gap_41_80": (list(range(1, 41)) + list(range(81, 101)), 60),
    "first_60_visible": (list(range(1, 61)), 100),
}
ENDPOINT = 100
LEVEL = Fraction(19, 20)


def write_rows(path, rows):
    with Path(path).open("w", newline="", encoding="utf-8") as out:
        writer = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def outcomes(frame, k, seed, draws):
    rng = random.Random(seed)
    sampled = Counter(max(rng.sample(frame, k)) for _ in range(draws))
    for rank, m in enumerate(frame, 1):
        if rank < k:
            continue
        # Take label m, and choose k-1 labels below it inside the observation frame.
        yield dict(m=m, ways=comb(rank - 1, k - 1), sampled=sampled[m],
                   corrected=estimate(m, k), upper=upper_bound(m, k, LEVEL))


def summarize(rows, weight_key, target):
    total = sum(r[weight_key] for r in rows)
    summary = {}
    for field in ("m", "corrected"):
        err = [(r[field] - target, r[weight_key]) for r in rows]
        summary[field + "_bias"] = float(Fraction(sum(e * w for e, w in err), total))
        summary[field + "_rmse"] = sqrt(sum(e * e * w for e, w in err) / total)
    hits = sum(r[weight_key] for r in rows if r["m"] <= target <= r["upper"])
    summary["coverage"] = hits / total
    return summary


def study(draws=2000, seed=20261202):
    if draws < 1:
        raise ValueError("draws must be positive")
    histogram, summaries = [], []
    for i, (name, (frame, count)) in enumerate(FRAMES.items()):
        for j, k in enumerate((2, 8, 20)):
            trial_seed = seed + 3 * i + j
            rows = list(outcomes(frame, k, trial_seed, draws))
            total_ways = comb(len(frame), k)
            if sum(r["ways"] for r in rows) != total_ways:
                raise ArithmeticError("incomplete outcome distribution")
            for r in rows:
                histogram.append(dict(scenario=name, k=k, seed=trial_seed, draws=draws,
                                      total_ways=total_ways, **r))
            for truth, target in (("endpoint", ENDPOINT), ("count", count)):
                exact = summarize(rows, "ways", target)
                observed = summarize(rows, "sampled", target)
                p = exact["coverage"]
                summaries.append(dict(scenario=name, k=k, truth=truth, value=target,
                                      **{"exact_" + key: val for key, val in exact.items()},
                                      **{"mc_" + key: val for key, val in observed.items()},
                                      coverage_mc_se=sqrt(p * (1 - p) / draws)))
    return histogram, summaries

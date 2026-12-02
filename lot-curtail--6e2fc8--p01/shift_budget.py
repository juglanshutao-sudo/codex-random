"""Exact workload and overrun probabilities for independent finite lots in one shift."""
import argparse
from collections import Counter
from fractions import Fraction
import json

from curtail import distribution, MODES


def workload(lot, sample, cutoff, defect_counts, mode, budget):
    masses = Counter({0: Fraction(1)})
    cached = {}
    for count in defect_counts:
        if count not in cached:
            by_time = Counter()
            for (t, _), weight in distribution(lot, count, sample, cutoff, mode).items():
                by_time[t] += weight
            cached[count] = by_time
        nxt = Counter()
        for prior, p in masses.items():
            for t, q in cached[count].items():
                nxt[t+prior] += p*q
        masses = nxt
    cdf = Fraction()
    summary = {}
    for t in sorted(masses):
        cdf += masses[t]
        for pct in [50, 90, 95, 99]:
            if 100*cdf >= pct:
                summary.setdefault(str(pct), t)
    return {"total_probability": str(sum(masses.values())), "quantiles": summary,
            "mean_inspected": str(sum(t*p for t,p in masses.items())),
            "p_exceeds_budget": str(sum((p for t,p in masses.items() if t > budget), Fraction())),
            "pmf": {str(t): str(masses[t]) for t in sorted(masses)}}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--lot", type=int, default=40)
    p.add_argument("--sample", type=int, default=15)
    p.add_argument("--accept", type=int, default=2)
    p.add_argument("--defects", type=int, nargs="+", default=[2,6,12])
    p.add_argument("--budget", type=int, default=40)
    p.add_argument("--mode", choices=MODES, default="both")
    a = p.parse_args()
    if a.budget < 0:
        p.error("Budget must be nonnegative.")
    try:
        print(json.dumps({"settings": vars(a), "shift": workload(a.lot,a.sample,a.accept,a.defects,a.mode,a.budget)}, indent=2))
    except ValueError as err:
        p.error(str(err))

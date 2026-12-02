"""Counterexample: consecutive inspection from a uniform random start on a fixed ring."""
import argparse
from collections import Counter
from fractions import Fraction
import json

from curtail import decision, distribution, metrics, validate


def compare(ring, n, cutoff):
    if not ring or set(ring) - set("01"):
        raise ValueError("Use a nonempty circular sequence of 0 (good) and 1 (defective).")
    validate(len(ring), ring.count("1"), n, cutoff)
    paths = Counter()
    mismatches = 0
    for start in range(len(ring)):
        items = [int(ring[(start + j) % len(ring)]) for j in range(n)]
        bad = 0
        for t in range(n + 1):
            outcome = decision("both", t, bad, n, cutoff)
            if outcome:
                paths[t, outcome] += 1
                mismatches += (outcome == "accept") != (sum(items) <= cutoff)
                break
            bad += items[t]
    observed = {key: Fraction(number, len(ring)) for key, number in paths.items()}
    random = distribution(len(ring), ring.count("1"), n, cutoff, "both")
    return {"ordered_ring": ring, "sample": n, "cutoff": cutoff,
            "fixed_verdict_mismatches": mismatches,
            "rotating_start": {k: str(v) for k, v in metrics(observed, n).items()},
            "random_permutation": {k: str(v) for k, v in metrics(random, n).items()}}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--ring", default="111100000000")
    p.add_argument("--sample", type=int, default=5)
    p.add_argument("--accept", type=int, default=1)
    a = p.parse_args()
    try:
        print(json.dumps(compare(a.ring, a.sample, a.accept), indent=2))
    except ValueError as err:
        p.error(str(err))

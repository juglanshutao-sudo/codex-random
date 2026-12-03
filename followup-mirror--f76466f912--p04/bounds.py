"""Sharp finite-cohort bounds under event-first integer observations."""
import csv
import json
import sys
from collections import Counter
from fractions import Fraction
from pathlib import Path

from mirror import lower_median, read_observations


def completion(observations, release):
    """Original E allows C>=X; original C requires T>X."""
    return [(x, max(x, release)) if status == "E" else (x + 1, x)
            for x, status in observations]


def identify(observations, horizon=None, requested_median=None):
    """No restriction on dependence or largest possible latent time."""
    if not observations:
        raise ValueError("the observation table is empty")
    times = [x for x, _ in observations]
    horizon = max(times) if horizon is None else horizon
    if horizon < 0:
        raise ValueError("horizon must be a nonnegative integer")
    n = len(times)
    rank = (n + 1) // 2
    censored = sorted(x for x, status in observations if status == "C")
    lower = lower_median(times)
    upper = censored[rank - 1] if len(censored) >= rank else None
    if requested_median is not None and (requested_median < lower or
                                         (upper is not None and requested_median > upper)):
        raise ValueError(f"median outside feasible range [{lower}, {upper if upper is not None else 'unbounded'}]")

    # These two completions simultaneously attain both curves through horizon
    # and every observation time. A later horizon just postpones the long C's.
    late = max(horizon, max(times)) + 1
    early_pairs = completion(observations, 0)
    late_pairs = completion(observations, late)
    pairs_for_target = completion(observations, requested_median) if requested_median is not None else None
    witnesses = []
    for i, (time, status) in enumerate(observations):
        row = dict(subject=i+1, time=time, status=status,
                   T_short=early_pairs[i][0], C_short=early_pairs[i][1],
                   T_late=late_pairs[i][0], C_late=late_pairs[i][1])
        if pairs_for_target is not None:
            row.update(T_target=pairs_for_target[i][0], C_target=pairs_for_target[i][1])
        witnesses.append(row)

    observed_counts = Counter(times)
    censor_counts = Counter(censored)
    remaining = may_exceed = n
    survival = []
    for time in sorted(set(times) | {horizon}):
        remaining -= observed_counts[time]
        may_exceed -= censor_counts[time]
        survival.append(dict(time=time, G_min=Fraction(remaining, n), G_max=Fraction(may_exceed, n)))
    return dict(n=n, rank=rank, median_lower=lower, median_upper=upper,
                horizon=horizon, late_release=late,
                short_witness_median=lower_median(c for _, c in early_pairs),
                late_witness_median=lower_median(c for _, c in late_pairs),
                requested_median=requested_median, survival=survival, witnesses=witnesses)


def add_bounds(subs):
    parser = subs.add_parser("bounds", help="identify feasible complete-cohort C medians and show latent witnesses")
    parser.add_argument("csv", type=Path)
    parser.add_argument("--horizon", type=int, help="also bound G at this clock tick")
    parser.add_argument("--median", type=int, help="construct a third completion with this feasible lower median")
    parser.add_argument("--json", action="store_true", help="median_upper=null means no finite upper bound")


def run_bounds(args):
    result = identify(read_observations(args.csv), args.horizon, args.median)
    if args.json:
        print(json.dumps(result, indent=2, default=str))
        return
    upper = result["median_upper"] if result["median_upper"] is not None else "unbounded"
    print(f"Complete-cohort C lower median, rank {result['rank']}/{result['n']}: "
          f"[{result['median_lower']}, {upper}]")
    print(f"Short / late witnesses: {result['short_witness_median']} / {result['late_witness_median']}. "
          f"Late C release = {result['late_release']}.")
    if args.median is not None:
        print(f"Additional witness for median {args.median}.")
    for section in ("survival", "witnesses"):
        print(f"\n{section}")
        rows = result[section]
        writer = csv.DictWriter(sys.stdout, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)

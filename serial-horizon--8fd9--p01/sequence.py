"""Finite-horizon endpoint monitoring under ordered uniform sampling without replacement."""
from fractions import Fraction
from functools import lru_cache
from itertools import permutations
from math import comb, factorial, perm

from horizon import infer, upper_bound


def look_level(confidence, horizon, method):
    if not isinstance(confidence, Fraction) or not 0 < confidence < 1:
        raise ValueError("confidence must be a fraction strictly between 0 and 1")
    if type(horizon) is not int or horizon < 1:
        raise ValueError("horizon must be a positive integer")
    if method == "per_look":
        return confidence
    if method == "equal_spend":
        return 1 - (1 - confidence) / horizon
    raise ValueError("unknown monitoring method")


def monitor(labels, horizon, confidence):
    """Replay observed prefixes with the same predeclared horizon at every look."""
    labels = list(labels)
    level = look_level(confidence, horizon, "equal_spend")
    if len(labels) > horizon:
        raise ValueError("observations exceed the predeclared horizon")
    infer(labels, confidence)  # check duplicates and validity for the entire stream
    rows = []
    maximum = 0
    for k, x in enumerate(labels, 1):
        maximum = max(maximum, x)
        rows.append(dict(look=k, label=x, observed_max=maximum,
                         per_look_upper=upper_bound(maximum, k, confidence),
                         simultaneous_upper=upper_bound(maximum, k, level)))
    return dict(planned_looks=horizon, confidence=str(confidence),
                alpha_per_look=str(1 - level), trajectory=rows)


def joint_counts(n, horizon, confidence, method):
    """Count valid ordered prefixes grouped by maximum, discarding first misses."""
    level = look_level(confidence, horizon, method)
    if not 1 <= horizon <= n:
        raise ValueError("require 1 <= horizon <= n")
    survivors = [0] * (n + 1)
    survivors[0] = 1
    rows = []
    for k in range(1, horizon + 1):
        next_counts = [0] * (n + 1)
        smaller = sum(survivors[:k])
        fixed_hits = width_total = 0
        for m in range(k, n + 1):
            # One extension from each smaller maximum. A current maximum m has
            # m-(k-1) available labels beneath it or equal to it in total.
            candidates = smaller + survivors[m] * (m - k + 1)
            upper = upper_bound(m, k, level)
            paths = factorial(k) * comb(m - 1, k - 1)
            if upper >= n:
                next_counts[m] = candidates
                fixed_hits += paths
            width_total += paths * (upper - m)
            smaller += survivors[m]
        survivors = next_counts
        total = perm(n, k)
        joint = sum(survivors)
        rows.append(dict(n=n, horizon=horizon, confidence=str(confidence), method=method,
                         look=k, local_alpha=1 - level, total_paths=total,
                         look_hits=fixed_hits, all_look_hits=joint,
                         look_coverage=Fraction(fixed_hits, total),
                         joint_coverage=Fraction(joint, total),
                         mean_width=Fraction(width_total, total)))
    return rows


def stopping_replays():
    """Replay an observable two-look policy for every possible ordered pair."""
    bound = lru_cache(None)(upper_bound)
    n, horizon, confidence = 20, 2, Fraction(4, 5)
    rows = []
    for first, second in permutations(range(1, n + 1), 2):
        stop = 1 if first <= 4 else 2
        for method in ("per_look", "equal_spend"):
            level = look_level(confidence, horizon, method)
            u1 = bound(first, 1, level)
            u2 = bound(max(first, second), 2, level)
            rows.append(dict(first=first, second=second, method=method, look_stopped=stop,
                             upper_first=u1, upper_second=u2, hit_first=int(n <= u1),
                             hit_second=int(n <= u2), hit_stopped=int(n <= (u1 if stop == 1 else u2)),
                             hit_both=int(n <= min(u1, u2))))
    return rows

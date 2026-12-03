"""Thresholds fitted from complete historical sequences only."""
from itertools import accumulate

from stopping import odds_threshold

POLICIES = ("position", "pooled", "empirical", "asls")
CURVES = ("constant", "ramp", "spike", "double")


def curve(name, n):
    ps = []
    for i in range(n):
        u = i / (n - 1) if n > 1 else 0.0
        if name == "constant":
            p = 1.8 / n
        elif name == "ramp":
            p = (0.4 + 2.8 * u) / n
        elif name == "spike":
            p = 0.82 if i == n // 2 else 1.4 / n
        elif name == "double":
            early = max(0, 1 - abs(u - 0.30) / 0.13)
            late = max(0, 1 - abs(u - 0.75) / 0.13)
            p = (0.25 + 5 * early + 8 * late) / n
        else:
            raise ValueError(f"unknown curve {name}")
        ps.append(min(1, max(0, p)))
    return ps


def asls_threshold(bits):
    successes = [i for i, bit in enumerate(bits) if bit]
    return successes[-2] + 1 if len(successes) >= 2 else 0


def fit(history, radius):
    # Only the historical bits and the window size enter this function.
    m, n = len(history), len(history[0])
    counts = [sum(col) for col in zip(*history)]
    prefix = [0, *accumulate(counts)]
    pooled = []
    for i in range(n):
        left, right = max(0, i - radius), min(n, i + radius + 1)
        pooled.append((prefix[right] - prefix[left], (right - left) * m))
    # A training sequence votes for every t between its penultimate success
    # (exclusive) and last success (inclusive). Empty sequences cast no votes.
    jumps = [0] * (n + 1)
    for bits in history:
        last = next((i for i in reversed(range(n)) if bits[i]), None)
        if last is not None:
            jumps[asls_threshold(bits)] += 1
            jumps[last + 1] -= 1
    votes = list(accumulate(jumps))[:n]
    return dict(position=odds_threshold([x / m for x in counts], [(x, m) for x in counts]),
                pooled=odds_threshold([x / k for x, k in pooled], pooled), empirical=votes.index(max(votes)),
                asls=asls_threshold(history[0]))

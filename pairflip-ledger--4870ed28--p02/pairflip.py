"""Integer score histograms and exact two-sided randomization tests."""
from collections import Counter
from fractions import Fraction


MAX_PAIRS = 32
MAX_STATES = 120_000


def validate_pairs(pairs):
    if not isinstance(pairs, list) or not 1 <= len(pairs) <= MAX_PAIRS:
        raise ValueError(f"pairs must contain 1 to {MAX_PAIRS} pairs")
    if any(not isinstance(row, list) or len(row) != 2 or
           any(type(x) is not int for x in row) for row in pairs):
        raise ValueError("each pair must be an array of two integer scores")


def check_budget(states):
    if states > MAX_STATES:
        raise ValueError(f"exact count exceeds {MAX_STATES} dynamic-program states")


def paired_histogram(pairs):
    """Count fair orientations, including multiplicity of tied scores."""
    paired = Counter({0: 1})
    for left, right in pairs:
        updated = Counter()
        difference = left - right
        for score, count in paired.items():
            updated[score + difference] += count
            updated[score - difference] += count
        check_budget(len(updated))
        paired = updated

    return paired


def balanced_histogram(values):
    m = len(values) // 2
    by_size = [Counter() for _ in range(m + 1)]
    by_size[0][0] = 1
    for seen, value in enumerate(values, start=1):
        # Descend in cardinality so a labelled unit is picked at most once.
        for size in range(min(m, seen), 0, -1):
            for subtotal, count in by_size[size - 1].items():
                by_size[size][subtotal + value] += count
        check_budget(sum(len(bucket) for bucket in by_size))
    total = sum(values)
    return Counter({2 * subtotal - total: count for subtotal, count in by_size[m].items()})


def histograms(pairs):
    return paired_histogram(pairs), balanced_histogram([value for pair in pairs for value in pair])


def tail_counts(histogram, magnitudes):
    mass = Counter()
    for score, count in histogram.items():
        mass[abs(score)] += count
    tails = {}
    running = 0
    for magnitude in sorted(magnitudes, reverse=True):
        running += mass[magnitude]
        tails[magnitude] = running
    return tails


def profile(pairs):
    return score_rows(*histograms(pairs))


def score_rows(paired, balanced):
    scores = sorted(set(paired) | set(balanced))
    magnitudes = {abs(score) for score in scores}
    paired_tail = tail_counts(paired, magnitudes)
    balanced_tail = tail_counts(balanced, magnitudes)
    n_paired, n_balanced = sum(paired.values()), sum(balanced.values())
    return [{
        "score": score, "paired_reachable": bool(paired[score]),
        "paired_count": paired[score], "paired_total": n_paired,
        "balanced_count": balanced[score], "balanced_total": n_balanced,
        "paired_tail": paired_tail[abs(score)], "balanced_tail": balanced_tail[abs(score)],
        "paired_p": Fraction(paired_tail[abs(score)], n_paired) if paired[score] else None,
        "balanced_p": Fraction(balanced_tail[abs(score)], n_balanced) if paired[score] else None,
    } for score in scores]


def rejection_rates(rows, alpha):
    n_paired = rows[0]["paired_total"]
    # The true assignment law stays paired for BOTH tests.
    return {f"{method}_risk": Fraction(sum(row["paired_count"] for row in rows
                                          if row["paired_reachable"] and row[f"{method}_p"] <= alpha), n_paired)
            for method in ("paired", "balanced")}


def observed_score(pairs, treated):
    if not isinstance(treated, list) or len(treated) != len(pairs) or any(
            x not in ("L", "R") for x in treated):
        raise ValueError("treated must contain one 'L' or 'R' for every pair")
    return sum((left - right) if side == "L" else (right - left)
               for (left, right), side in zip(pairs, treated))

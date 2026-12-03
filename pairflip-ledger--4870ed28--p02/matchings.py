"""Exact conditional and marginal experiments over uniformly paired labelled units."""
from collections import Counter
from fractions import Fraction
from math import comb, factorial
import json

from pairflip import MAX_PAIRS, balanced_histogram, paired_histogram, rejection_rates, score_rows


def perfect_matchings(n):
    """Number of unordered perfect matchings of an even number of labelled units."""
    return factorial(n) // (2 ** (n // 2) * factorial(n // 2))


def general_structures(units):
    if not units:
        yield ()
        return
    first, others = units[0], units[1:]
    for i, partner in enumerate(others):
        for rest in general_structures(others[:i] + others[i + 1:]):
            yield ((first, partner),) + rest


def matching_counts(values):
    if not isinstance(values, list) or not 2 <= len(values) <= MAX_PAIRS * 2 or len(values) % 2:
        raise ValueError(f"each pool needs an even number of scores from 2 to {2 * MAX_PAIRS}")
    if any(type(x) is not int for x in values):
        raise ValueError("pool scores must be integers")
    levels = Counter(values)
    if len(levels) == 1:
        value = values[0]
        return {((value, value),) * (len(values) // 2): perfect_matchings(len(values))}
    if len(levels) > 2:
        if len(values) > 12:
            raise ValueError("pools with more than two distinct scores support at most 12 units")
        return Counter(tuple(sorted(pairs)) for pairs in general_structures(sorted(values)))

    low, high = sorted(levels)
    a, b = levels[low], levels[high]
    result = {}
    for mixed in range(a % 2, min(a, b) + 1, 2):
        structure = ((low, low),) * ((a - mixed) // 2) + ((low, high),) * mixed
        structure += ((high, high),) * ((b - mixed) // 2)
        count = comb(a, mixed) * comb(b, mixed) * factorial(mixed)
        result[structure] = count * perfect_matchings(a - mixed) * perfect_matchings(b - mixed)
    return result


def compare_matchings(name, values, alphas):
    structures = matching_counts(values)
    m = len(values) // 2
    balanced = balanced_histogram(values)
    balanced_total = sum(balanced.values())
    n_match = perfect_matchings(2 * m)
    joint_total = n_match * 2**m
    if sum(structures.values()) != n_match or joint_total != balanced_total * factorial(m):
        raise ArithmeticError("matching totals disagree with labelled combinatorics")
    structure_rows = []
    score_counts = Counter()
    for pairs, count in sorted(structures.items()):
        paired = paired_histogram(pairs)
        for score, orientations in paired.items():
            score_counts[score] += count * orientations
        rows = score_rows(paired, balanced)
        for alpha in alphas:
            structure_rows.append({
                "pool": name, "alpha": alpha,
                "structure": json.dumps(pairs, separators=(",", ":")),
                "unequal_pairs": sum(a != b for a, b in pairs), "labelled_matchings": count,
                "matching_probability": Fraction(count, n_match), **rejection_rates(rows, alpha),
            })

    # Each balanced treated subset is compatible with m! labelled matchings.
    distribution = []
    for score in sorted(set(balanced) | set(score_counts)):
        marginal = Fraction(score_counts[score], joint_total)
        direct = Fraction(balanced[score], balanced_total)
        if marginal != direct:
            raise ArithmeticError(f"marginalization failed at score {score}")
        distribution.append({"pool": name, "score": score, "joint_count": score_counts[score],
                             "joint_total": joint_total, "balanced_count": balanced[score],
                             "balanced_total": balanced_total, "probability": marginal})

    # Use the complete-design law directly for this independent risk calculation.
    complete_rows = score_rows(balanced, balanced)
    marginals = []
    for alpha in alphas:
        subset = [r for r in structure_rows if r["alpha"] == alpha]
        paired_risk = sum(r["matching_probability"] * r["paired_risk"] for r in subset)
        pooled_risk = sum(r["matching_probability"] * r["balanced_risk"] for r in subset)
        direct_risk = rejection_rates(complete_rows, alpha)["balanced_risk"]
        if pooled_risk != direct_risk:
            raise ArithmeticError("marginal and complete-design rejection rates differ")
        marginals.append({
            "pool": name, "alpha": alpha, "distinct_structures": len(structures),
            "labelled_matchings": n_match, "marginal_paired_risk": paired_risk,
            "marginal_balanced_risk": pooled_risk, "direct_balanced_risk": direct_risk,
            "min_conditional_balanced_risk": min(r["balanced_risk"] for r in subset),
            "max_conditional_balanced_risk": max(r["balanced_risk"] for r in subset),
        })
    return structure_rows, marginals, distribution

"""Exact occupancy law for short paths, using the next feasible dimer as the state transition."""
from collections import defaultdict
from fractions import Fraction
from functools import cache
from math import sqrt


@cache
def available_law(mask):
    edges = [3 << i for i in range(mask.bit_length() - 1) if (mask >> i) & 3 == 3]
    if not edges:
        return {0: Fraction(1)}
    probabilities = defaultdict(Fraction)
    for edge in edges:
        for occupied, chance in available_law(mask ^ edge).items():
            probabilities[occupied + 2] += chance / len(edges)
    return dict(probabilities)


def ring_law(gaps):
    # Restrictions of a uniform edge order to disjoint gaps are independent.
    law = {0: Fraction(1)}
    for gap in gaps:
        updated = defaultdict(Fraction)
        for old_sites, old_prob in law.items():
            for new_sites, new_prob in available_law((1 << gap) - 1).items():
                updated[old_sites + new_sites] += old_prob * new_prob
        law = updated
    return dict(sorted(law.items()))


def distribution_diagnostics(layout, counts):
    law = ring_law(layout['gaps'])
    expected = sum(k * p for k,p in law.items())
    variance = sum((k - expected)**2 * p for k,p in law.items())
    if (sum(law.values()) != 1 or expected != Fraction(layout['exact_sites'])
            or max(law) != layout['capacity_sites'] or set(counts) - set(law)
            or sum(counts.values()) != layout['trials']):
        raise RuntimeError('Exact distribution and experiment disagree on a model invariant')
    return dict(
        variance_sites_squared=str(variance),
        predicted_mc_se_sites=sqrt(float(variance) / layout['trials']),
        probability_at_capacity=str(law[max(law)]),
        outcomes=[dict(sites=k, probability=str(p), draws=counts[k]) for k,p in law.items()],
    )

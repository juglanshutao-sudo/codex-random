"""Exhaustive mass and unranking certificate independent of RNG frequencies."""
import json
from fractions import Fraction
from math import prod

from partitions import acceptance, counts, integer_weights, unrank


def ascending(n, minimum=1):
    if not n:
        yield ()
    for first in range(minimum, n + 1):
        for tail in ascending(n - first, first):
            yield (first,) + tail


def certify():
    cases = masses = 0
    sizes = []
    for n in range(13):
        shapes = list(ascending(n))
        sizes.append(len(shapes))
        for k in range(n + 1):
            rows = counts(n, k)
            for s in range(n + 1):
                expected = {p for p in ascending(s) if not p or p[-1] <= k}
                actual = {tuple(unrank(rows, s, u)) for u in range(rows[k][s])}
                assert expected == actual and len(actual) == rows[k][s]
            for q in map(Fraction, ("1/3", "2/3", "5/6")):
                weights = integer_weights(rows[k], q)
                maximum = max(weights)
                # Enumerate each possible accepted final shape. Large multiplicities
                # must match it exactly; the uniform completion selects one small shape.
                total = Fraction(0)
                first = None
                for shape in shapes:
                    large_mass = prod(((1 - q**j) * (q**j)**shape.count(j)
                                       for j in range(k + 1, n + 1)), start=Fraction(1))
                    r = sum(p for p in shape if p <= k)
                    mass = large_mass * Fraction(weights[r], maximum) / rows[k][r]
                    if first is None:
                        first = mass
                    assert mass == first and mass > 0
                    total += mass
                    masses += 1
                assert total == acceptance(n, k, q)
                assert first / total == Fraction(1, len(shapes))
                cases += 1
    return {"n": [0, 12], "q": ["1/3", "2/3", "5/6"], "all_k": True,
            "certified_cases": cases, "shape_masses": masses,
            "independently_enumerated_counts": sizes}


if __name__ == "__main__":
    print(json.dumps(certify(), indent=2))

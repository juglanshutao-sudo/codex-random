"""Offline explicit enumeration. Uses chronological suffix matching and beta integrals."""
from fractions import Fraction
from itertools import product
from math import comb, prod


def shapes(suffix, remaining):
    if remaining == 0:
        yield (suffix,), Fraction(1)
        return
    yield (suffix,), Fraction(1, 2)
    for (a, pa), (b, pb) in product(shapes("0" + suffix, remaining - 1),
                                     shapes("1" + suffix, remaining - 1)):
        yield a + b, pa * pb / 2


def kt_integral(a, b):
    return Fraction(comb(2*a, a) * comb(2*b, b), 4**(a+b) * comb(a+b, a))


def enumerate_models(history, bits):
    if len(history) > 3:
        raise ValueError("explicit audit supports depth 0 through 3")
    observations = [(history + bits[:i], bit) for i, bit in enumerate(bits)]
    terms = []
    for leaves, prior in shapes("", len(history)):
        counts = {leaf: [0, 0] for leaf in leaves}
        for past, bit in observations:
            leaf = next(leaf for leaf in leaves if past.endswith(leaf))
            counts[leaf][int(bit)] += 1
        marginal = prod(kt_integral(*pair) for pair in counts.values())
        terms.append((leaves, prior, marginal, prior * marginal))
    return terms


def group_by_active_leaf(history, bits, terms, extensions, marginal):
    """Group current and extended model joint masses by the leaf used at forecast time."""
    past = history + bits
    rows = [{"depth": d, "suffix": past[-d:] if d else "", "mass": Fraction(0),
             "p0_contribution": Fraction(0), "p1_contribution": Fraction(0)}
            for d in range(len(history) + 1)]
    for column, models in zip(("mass", "p0_contribution", "p1_contribution"), (terms, *extensions)):
        for leaves, _, _, joint in models:
            leaf = next(suffix for suffix in leaves if past.endswith(suffix))
            rows[len(leaf)][column] += joint / marginal
    return rows

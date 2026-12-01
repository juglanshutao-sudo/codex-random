"""Single-sample finite-lot acceptance with exact rational comparisons."""
from bisect import bisect_left, bisect_right
from fractions import Fraction
from functools import lru_cache
from itertools import accumulate
from math import comb

MAX_LOT = 500


def validate(size, draw, defects):
    if not 1 <= size <= MAX_LOT:
        raise ValueError(f"lot size must be 1..{MAX_LOT}")
    if not 1 <= draw <= size or not 0 <= defects <= size:
        raise ValueError("require 1 <= draw <= size and 0 <= defects <= size")


def risk_level(value):
    try:
        beta = Fraction(value)
    except (ValueError, ZeroDivisionError) as exc:
        raise ValueError("risk must be a fraction or decimal strictly between 0 and 1") from exc
    if not 0 < beta < 1:
        raise ValueError("risk must be strictly between 0 and 1")
    return beta


@lru_cache(maxsize=256)
def distributions(size, draw, defects):
    validate(size, draw, defects)
    good = size - defects
    lo, hi = max(0, draw - good), min(draw, defects)
    hyper_mass = (
        comb(defects, x) * comb(good, draw - x) if lo <= x <= hi else 0
        for x in range(draw + 1)
    )
    bin_mass = (
        comb(draw, x) * defects**x * good**(draw-x)
        for x in range(draw + 1)
    )
    return tuple(
        tuple(Fraction(count, total) for count in accumulate(masses))
        for masses, total in ((hyper_mass, comb(size, draw)), (bin_mass, size**draw))
    )


def at(table, cutoff):
    if not -1 <= cutoff < len(table):
        raise ValueError("acceptance cutoff must be -1..draw")
    return Fraction(0) if cutoff == -1 else table[cutoff]


def plan(size, draw, defects, beta):
    beta = risk_level(beta)
    exact, approx = distributions(size, draw, defects)
    ce = bisect_right(exact, beta) - 1
    cb = bisect_right(approx, beta) - 1
    return ce, cb, at(exact, ce), at(exact, cb), at(approx, cb)


def upper(size, draw, observed, beta):
    validate(size, draw, 0)
    beta = risk_level(beta)
    if not 0 <= observed <= draw:
        raise ValueError("observed defect count must be 0..draw")
    bounds = []
    for model in (0, 1):
        low, high = 0, size + 1
        while high - low > 1:
            mid = (low + high) // 2
            if distributions(size, draw, mid)[model][observed] > beta:
                low = mid
            else:
                high = mid
        bounds.append(low)
    return tuple(bounds)


def human_rate(value):
    return {"fraction": str(value), "decimal": float(value)}


def counts(size, draw, defects, model):
    """Cumulative integer weights with a shared denominator, including off-support x."""
    if model == "exact":
        lo, hi = max(0, draw + defects - size), min(draw, defects)
        weight = comb(defects, lo) * comb(size-defects, draw-lo)
        total = comb(size, draw)
    else:
        lo, hi = (draw, draw) if defects == size else (0, draw if defects else 0)
        weight = size**draw if lo == draw else (size-defects)**draw
        total = size**draw
    out = [0] * lo
    s = 0
    for x in range(lo, hi+1):
        s += weight
        out.append(s)
        if x < hi:
            if model == "exact":
                weight = weight * (defects-x) * (draw-x) // ((x+1) * (size-defects-draw+x+1))
            else:
                weight = weight * (draw-x) * defects // ((x+1) * (size-defects))
    out.extend([total] * (draw-hi))
    return out, total


def minimum_design(size, good, bad, alpha, beta):
    """Search sample sizes in ascending order; ties choose the largest safe cutoff."""
    validate(size, 1, good)
    validate(size, 1, bad)
    if good >= bad:
        raise ValueError("require good defect count < bad defect count")
    alpha, beta = risk_level(alpha), risk_level(beta)
    answer = {"exact": None, "binomial": None}
    for model in answer:
        for draw in range(1, size+1):
            lower, total = counts(size, draw, good, model)
            # ceil((1-alpha)*total) catches inclusive lower-bound equality.
            producer_min = total - (alpha.numerator * total // alpha.denominator)
            first = bisect_left(lower, producer_min)
            upper_counts, total = counts(size, draw, bad, model)
            last = bisect_right(upper_counts, beta.numerator * total // beta.denominator)-1
            if first > last:
                continue
            good_h, good_b = distributions(size, draw, good)
            bad_h, bad_b = distributions(size, draw, bad)
            model_index = int(model == "binomial")
            actual_alpha, actual_beta = 1-at(good_h, last), at(bad_h, last)
            answer[model] = dict(
                n=draw, feasible_cutoffs=[first, last], chosen_cutoff=last,
                predicted_producer_risk=human_rate(1-at((good_h, good_b)[model_index], last)),
                predicted_consumer_risk=human_rate(at((bad_h, bad_b)[model_index], last)),
                actual_producer_risk=human_rate(actual_alpha), actual_consumer_risk=human_rate(actual_beta),
                actual_meets_both=actual_alpha <= alpha and actual_beta <= beta)
            break
    return answer

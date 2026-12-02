"""Compound Poisson coefficients, a finite circular transform and its wrap audit."""
import cmath
import math

CASES = {
    "zero-mix": {0: 0.25, 1: 0.25, 4: 0.5},
    "stride-3": {3: 1.0},
    "two-step": {1: 0.5, 7: 0.5},
}


def validate(rate, mass, length, tilt, keep):
    if not math.isfinite(rate) or not 0 <= rate <= 100:
        raise ValueError("rate must be finite and between 0 and 100")
    if not 2 <= length <= 512 or not 1 <= keep < length:
        raise ValueError("require 2 <= length <= 512 and 1 <= keep < length")
    if not math.isfinite(tilt) or not 0 <= tilt <= 64:
        raise ValueError("tilt (theta times length) must be between 0 and 64")
    if not mass or any(type(j) is not int or not 0 <= j <= 128 for j in mass):
        raise ValueError("step sizes must be integers between 0 and 128")
    if any(not math.isfinite(p) or p < 0 for p in mass.values()):
        raise ValueError("probabilities must be finite and nonnegative")
    if not math.isclose(math.fsum(mass.values()), 1, rel_tol=0, abs_tol=2e-15):
        raise ValueError("step probabilities must sum to 1")


def cutoff(rate, tolerance=1e-14):
    """After n terms, tail <= p[n+1]/(1-rate/(n+2)) by decreasing ratios."""
    n = 0
    pn = math.exp(-rate)
    while True:
        next_probability = pn * rate / (n + 1)
        ratio = rate / (n + 2)
        if ratio < 1 and next_probability / (1 - ratio) <= tolerance:
            return n, next_probability / (1 - ratio)
        n += 1
        pn = next_probability


def panjer(rate, mass, last):
    positive = [(j, p) for j, p in mass.items() if j and p]
    result = [math.exp(rate * (mass.get(0, 0) - 1))]
    for k in range(1, last + 1):
        result.append(rate / k * math.fsum(j*p*result[k-j] for j,p in positive if j <= k))
    return result


def transform(rate, mass, length, tilt):
    """t = theta * length. Apply radius to true step size before reducing its phase."""
    roots = [cmath.exp(2j * math.pi * u / length) for u in range(length)]
    weights = [(j, p * math.exp(-tilt*j/length)) for j, p in mass.items()]
    spectrum = []
    for u in range(length):
        severity = sum(w * roots[u*j % length] for j, w in weights)
        spectrum.append(cmath.exp(rate * (severity - 1)))
    output = []
    for k in range(length):
        real_sum = math.fsum((value * roots[-k*u % length]).real
                             for u, value in enumerate(spectrum))
        output.append(real_sum * math.exp(tilt*k/length) / length)
    return output


def audit(rate, mass, length, tilt, keep):
    validate(rate, mass, length, tilt, keep)
    count_limit, tail_bound = cutoff(rate)
    last = max(length-1, count_limit * max(j for j, p in mass.items() if p))
    reference = panjer(rate, mass, last)
    estimate = transform(rate, mass, length, tilt)
    buckets = []
    for k, computed in enumerate(estimate):
        indices = range(k+length, last+1, length)
        contributions = math.fsum(reference[i] * math.exp(-tilt*((i-k)//length))
                                  for i in indices)
        missing_turn = len(indices) + 1
        error = computed - reference[k]
        buckets.append(dict(k=k, reference=reference[k], estimate=computed,
                            signed_error=error, explained_wrap=contributions,
                            residual=error-contributions,
                            omitted_wrap_bound=tail_bound * math.exp(-tilt*missing_turn)))
    prefix = buckets[:keep]
    worst = max(prefix, key=lambda b: abs(b["signed_error"]))
    summary = dict(rate=rate, length=length, tilt=tilt, keep=keep,
                   prefix_bias=math.fsum(b["signed_error"] for b in prefix),
                   max_prefix_error=abs(worst["signed_error"]), worst_k=worst["k"],
                   end_residual=buckets[-1]["residual"], count_limit=count_limit,
                   reference_last=last, count_tail_bound=tail_bound,
                   end_omitted_bound=buckets[-1]["omitted_wrap_bound"])
    return summary, buckets, reference


def donors(reference, length, tilt, k):
    return [dict(source=i, turn=(i-k)//length, probability=reference[i],
                 contribution=reference[i]*math.exp(-tilt*((i-k)//length)))
            for i in range(k+length, len(reference), length)]

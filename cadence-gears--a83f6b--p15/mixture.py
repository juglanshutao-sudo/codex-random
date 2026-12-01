"""Regularized, one-dimensional Gaussian mixture for log development."""
from math import exp, isfinite, log, pi, sqrt

MIN_SD = 0.015  # About 1.5% variation in metres per revolution.


def posterior(x, components):
    scores = [log(weight) - log(sd) - 0.5 * log(2 * pi)
              - 0.5 * ((x - mean) / sd) ** 2 for mean, sd, weight in components]
    peak = max(scores)
    relative = [exp(s - peak) for s in scores]
    total = sum(relative)
    return [v / total for v in relative], peak + log(total)


def optimize(xs, means):
    k = len(means)
    span = max(xs) - min(xs)
    comps = [(m, max(MIN_SD, span / (3 * k)), 1 / k) for m in means]
    previous = float('-inf')
    # Center local sums to limit cancellation even for nearly constant bands.
    for step in range(1, 201):
        sums = [[0.0, 0.0, 0.0] for _ in means]
        likelihood = 0.0
        for x in xs:
            prob, ll = posterior(x, comps)
            likelihood += ll
            for j, (p, accum) in enumerate(zip(prob, sums)):
                delta = x - comps[j][0]
                accum[0] += p
                accum[1] += p * delta
                accum[2] += p * delta * delta
        if abs(likelihood - previous) < 1e-7 * len(xs):
            return likelihood, sorted(comps), step
        previous = likelihood
        new = []
        for (mass, dx, dx2), (old, _, _) in zip(sums, comps):
            if mass < 0.1:
                return None
            shift = dx / mass
            sd = sqrt(max(MIN_SD**2, dx2 / mass - shift**2))
            new.append((old + shift, sd, mass / len(xs)))
        comps = new
    return None


def fit(xs, k):
    xs = sorted(xs)
    if not 1 <= k <= 24 or len(xs) < max(12, 5 * k):
        raise ValueError("need 1..24 bands and at least max(12, 5 × bands) stable calibration rows")
    if not all(isfinite(x) for x in xs):
        raise ValueError("non-finite calibration feature")
    n = len(xs)
    starts = [[xs[int((j + 0.5) * n / k)] for j in range(k)],
              [xs[0] + (j + 0.5) * (xs[-1] - xs[0]) / k for j in range(k)]]
    # Large gaps seed infrequent but distinct gears that quantiles may miss.
    cuts = sorted(sorted(range(1, n), key=lambda i: xs[i] - xs[i-1], reverse=True)[:k-1])
    starts.append([xs[(a + b - 1) // 2] for a, b in zip([0]+cuts, cuts+[n])])
    best = None
    for initial in starts:
        fitted = optimize(xs, initial)
        if fitted:
            ll, comps, steps = fitted
            supported = all(w*n >= 4.0 - 1e-8 for _, _, w in comps)
            distinct = all(right[0] - left[0] >= MIN_SD for left, right in zip(comps, comps[1:]))
            if supported and distinct and (best is None or ll > best[0]):
                best = ll, comps, steps
    if best is None:
        raise ValueError("requested bands lack distinct, supported calibration clusters")
    return best

"""Two-sided 95% intervals for an independent binomial count (standard library)."""
import math

ALPHA_HALF = .025
Z95 = 1.959963984540054


def wilson(k, n):
    q = k/n
    d = 1 + Z95**2/n
    center = (q + Z95**2/(2*n))/d
    half = Z95 * math.sqrt(q*(1-q)/n + Z95**2/(4*n*n))/d
    return [0.0 if k == 0 else max(0.0, center-half),
            1.0 if k == n else min(1.0, center+half)]


def lower_endpoint(k, n):
    """Invert P_q(X >= k)=.025 below k/n. Sum outward from k in a decreasing tail."""
    if k == 0:
        return 0.0
    if k == n:
        return math.exp(math.log(ALPHA_HALF)/n)
    log_coefficient = math.lgamma(n+1) - math.lgamma(k+1) - math.lgamma(n-k+1)
    lo, hi = 0.0, k/n
    for _ in range(60):
        q = (lo+hi)/2
        # Ratios of adjacent PMFs avoid enormous binomial coefficients.
        term = total = 1.0
        for j in range(k, n):
            term *= ((n-j)/(j+1)) * (q/(1-q))
            total += term
            if term <= 1e-16 * total:
                break
        log_tail = log_coefficient + k*math.log(q) + (n-k)*math.log1p(-q) + math.log(total)
        if log_tail < math.log(ALPHA_HALF):
            lo = q
        else:
            hi = q
    return (lo+hi)/2


def exact_binomial(k, n):
    """Equal-tailed Clopper–Pearson; 'exact' refers to the discrete sampling law."""
    if not 0 <= k <= n or n < 1:
        raise ValueError("binomial count requires 0 <= k <= n and n >= 1")
    if k == 0:
        return [0.0, -math.expm1(math.log(ALPHA_HALF)/n)]
    return [lower_endpoint(k, n), 1 - lower_endpoint(n-k, n)]

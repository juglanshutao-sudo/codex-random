"""Order-statistic weights and risk in the symmetric, point-contaminated uniform model."""
from fractions import Fraction
from functools import cache
from math import comb, fsum


@cache
def hd_weights(n):
    """Exact Harrell–Davis median weights via the integer beta/binomial identity."""
    if type(n) is not int or n < 1 or n % 2 == 0:
        raise ValueError("Use a positive odd sample size.")
    a = (n + 1) // 2
    denominator = n**n
    cdfs = [sum(comb(n, j) * i**j * (n-i)**(n-j) for j in range(a, n+1))
            for i in range(n+1)]
    return tuple(Fraction(right-left, denominator) for left, right in zip(cdfs, cdfs[1:]))


def median_weights(n):
    return tuple(Fraction(i == n//2) for i in range(n))


def estimates(values, weights):
    ordered = sorted(values)
    if len(ordered) != len(weights) or not ordered:
        raise ValueError("Supply matching nonempty data and weights.")
    return ordered[len(ordered)//2], fsum(w*x for w, x in zip(weights, ordered))


@cache
def conditional_terms(weights, left, right):
    """Given extreme counts, return extreme coefficient, clean mean and clean variance."""
    n = len(weights)
    m = n-left-right
    clean = weights[left:n-right]
    extreme = sum(weights[n-right:]) - sum(weights[:left])
    mean = sum(w*Fraction(2*i-m-1, m+1) for i, w in enumerate(clean, 1))
    # Cov(U_i,U_j)=i(m+1-j)/[(m+1)^2(m+2)], i<=j, for the [0,1] order statistics.
    # Multiplying by 4 converts to [-1,1]. The triangular sum counts off-diagonals twice.
    prefix = var_numerator = 0
    for j, w in enumerate(clean, 1):
        var_numerator += (m+1-j)*w*(2*prefix + j*w)
        prefix += j*w
    variance = Fraction(4*var_numerator, (m+1)**2*(m+2))
    return extreme, mean, variance


def risk(weights, epsilon, amplitude):
    """Exact MSE, conditioning on the numbers of -A and +A observations."""
    n = len(weights)
    epsilon = Fraction(epsilon)
    if not 0 <= epsilon < 1 or amplitude < 1:
        raise ValueError("Require 0 <= epsilon < 1 and amplitude >= 1.")
    result = Fraction()
    for k in range(n+1):
        pk = comb(n,k) * (epsilon/2)**k * (1-epsilon)**(n-k)
        if not pk:
            continue
        for left in range(k+1):
            extreme, mean, variance = conditional_terms(weights, left, k-left)
            result += pk * comb(k,left) * ((amplitude*extreme+mean)**2+variance)
    return result


def worst_percent(values):
    """Average the top 1% of absolute errors, with fractional mass at the threshold."""
    if not values:
        raise ValueError("No replicates.")
    ordered = sorted(map(abs, values), reverse=True)
    whole, extra = divmod(len(ordered), 100)
    return (100*fsum(ordered[:whole]) + extra*ordered[whole])/len(ordered)

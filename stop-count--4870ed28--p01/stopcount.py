"""Exact stopping-state probabilities for independent Bernoulli trials."""
from decimal import Decimal
from fractions import Fraction
from functools import lru_cache
from math import comb, exp, frexp, fsum, isfinite, ldexp, log, log1p, sqrt
from statistics import NormalDist


def finite_mass(coefficient, successes, failures, p):
    """Evaluate a finite-design weight, keeping its power of two separate."""
    if isinstance(p, Fraction):
        return coefficient * p**successes * (1-p)**failures
    # Finite designs have at most 512 draws. Products of these mantissas
    # remain normal until the final ldexp, even for subnormal probabilities.
    ps, es = frexp(p)
    pf, ef = frexp(1-p)
    mantissa = coefficient * ps**successes * pf**failures
    return ldexp(mantissa, es*successes + ef*failures)


def capped(r, cap, p):
    """Enumerate (trials, successes, stop reason, probability)."""
    for t in range(r, cap + 1):
        yield t, r, 'hit', finite_mass(comb(t-1,r-1),r,t-r,p)
    for k in range(r):
        yield cap, k, 'cap', finite_mass(comb(cap,k),k,cap-k,p)


def estimates(t, k, reason):
    """Observed proportion and conditional expectation of first success indicator."""
    proportion = Fraction(k, t)
    if reason == 'hit' and t > 1:
        return proportion, Fraction(k - 1, t - 1)
    return proportion, proportion


@lru_cache(maxsize=5000)
def log_coefficients(n, k):
    return tuple(log(comb(n, i)) for i in range(k + 1))


def binom_cdf(n, k, p):
    """P[X <= k]; only complement if the requested CDF is on the large side."""
    if k < 0:
        return 0.0
    if k >= n or p == 0:
        return 1.0
    if p == 1:
        return 0.0
    if k > n // 2 and k >= n*p:
        return 1.0 - binom_cdf(n, n - k - 1, 1.0 - p)
    lp, lq = log(p), log1p(-p)
    total = fsum(exp(c + i*lp + (n-i)*lq)
                 for i, c in enumerate(log_coefficients(n,k)))
    return min(1.0, total)


@lru_cache(maxsize=12000)
def cdf_root(n, k, target):
    lo, hi = 0.0, 1.0
    for _ in range(52):
        mid = (lo + hi) / 2
        if binom_cdf(n,k,mid) > target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


@lru_cache(maxsize=12000)
def intervals(t, k, reason, confidence=.95):
    """Return closed stopping-order, fixed Clopper–Pearson, and Wald intervals."""
    half = (1.0 - confidence) / 2
    low = cdf_root(t,k-1,1.0-half) if k else 0.0
    high = cdf_root(t,k,half) if k < t else 1.0
    stop_high = cdf_root(t-1,k-1,half) if reason == 'hit' and k < t else high
    prop = k / t
    width = NormalDist().inv_cdf(1.0-half) * sqrt(prop*(1-prop)/t)
    return (low,stop_high), (low,high), (max(0.0,prop-width), min(1.0,prop+width))


def exact_cdf(n, k, p):
    return sum(comb(n,j)*p**j*(1-p)**(n-j) for j in range(k+1))


def covers(name, t, k, reason, p, confidence, lo, hi):
    # Bisection endpoints can straddle an exactly equal decimal parameter.
    if name == 'wald' or min(abs(lo-p), abs(hi-p)) > 2e-13 or p in (0,1):
        return int(lo <= p <= hi)
    prob = Fraction(str(p))
    half = (1-Fraction(str(confidence)))/2
    upper_n, upper_k = t, k
    if name == 'stop' and reason == 'hit':
        upper_n, upper_k = t-1, k-1
    return int(1-exact_cdf(t,k-1,prob) >= half
               and exact_cdf(upper_n,upper_k,prob) >= half)


def inverse(r, limit, p):
    """Log masses avoid propagating underflow from an unlikely first state."""
    for t in range(r, limit + 1):
        if p == 1:
            mass = float(t == r)
        else:
            mass = exp(log(comb(t-1,r-1)) + r*log(p) + (t-r)*log1p(-p))
        yield t, r, 'hit', mass


def analyze(design, r, p, cap=30, limit=600, confidence=.95):
    """Enumerate a design and return auditable state rows and weighted metrics."""
    if design not in ('fixed', 'capped', 'inverse'):
        raise ValueError('design must be fixed, capped, or inverse')
    if not 0 <= p <= 1 or not .001 <= confidence <= .999:
        raise ValueError('p must be in [0,1] and confidence in [.001,.999]')
    if design == 'inverse':
        if not 1 <= r <= min(64,limit) or limit > 4000 or p == 0:
            raise ValueError('inverse requires p>0, 1<=r<=64, r<=limit<=4000')
        states = inverse(r,limit,p)
        tail = binom_cdf(limit,r-1,p)
    else:
        if not 1 <= cap <= 512 or (design == 'capped' and not 1 <= r <= cap):
            raise ValueError('require 1<=cap<=512 and (for capped) 1<=r<=cap')
        if design == 'fixed':
            states = ((cap,k,'fixed',finite_mass(comb(cap,k),k,cap-k,p))
                      for k in range(cap+1))
        else:
            states = capped(r,cap,p)
        tail = 0.0

    rows = []
    for t,k,reason,weight in states:
        raw, cond = map(float, estimates(t,k,reason))
        row = dict(t=t, k=k, reason=reason, mass=float(weight),
                   proportion=raw, conditional=cond)
        for name, (lo,hi) in zip(('stop','fixed_cp','wald'),
                                  intervals(t,k,reason,confidence)):
            row[name+'_lo'] = lo
            row[name+'_hi'] = hi
            row[name+'_covers'] = covers(name,t,k,reason,p,confidence,lo,hi)
        rows.append(row)

    def expectation(f):
        return fsum(row['mass']*f(row) for row in rows)

    if design == 'inverse':
        mean_trials = r/p
        if not isfinite(mean_trials):
            mean_trials = str(Decimal(r) / Decimal(str(p)))
    elif design == 'fixed':
        mean_trials = float(cap)
    else:
        # The exact capped mean belongs to [r, cap], even at p=0 or p=1.
        mean_trials = min(float(cap),max(float(r),expectation(lambda row: row['t'])))

    summary = dict(states=len(rows), mass=expectation(lambda row: 1.0), tail_mass=tail,
                   cap_mass=expectation(lambda row: row['reason'] == 'cap'),
                   mean_trials=mean_trials)
    for key in ('proportion', 'conditional'):
        # Subtract p after summation so omitted expectation is nonnegative.
        summary['bias_'+key] = expectation(lambda row: row[key]) - p
        summary['mse_'+key] = expectation(lambda row: (row[key]-p)**2)
    for name in ('stop','fixed_cp','wald'):
        summary['cover_'+name] = expectation(lambda row: row[name+'_covers'])
        summary['length_'+name] = expectation(lambda row: row[name+'_hi']-row[name+'_lo'])
    return rows, summary


def matching_cost(design, r, cap, p):
    """Exact target for mixing, retaining rare budgets below an integer mean."""
    prob = Fraction(str(p))
    if design == 'inverse':
        return r / prob
    if design != 'capped':
        raise ValueError('cost matching applies to capped or inverse designs')
    if prob == 0 or r == cap:
        return Fraction(cap)
    if prob == 1:
        return Fraction(r)
    # E[C-T] = p^r sum_{t=r}^{C-1} (C-t) choose(t-1,r-1) (1-p)^(t-r).
    # Evaluate this polynomial with a common integer denominator.
    yes, denominator = prob.as_integer_ratio()
    no = denominator - yes
    numerator = 0
    scale = 1
    for t in range(cap-1,r-1,-1):
        numerator = numerator*no + (cap-t)*comb(t-1,r-1)*scale
        scale *= denominator
    saving = Fraction(yes**r * numerator, denominator**(cap-1))
    return cap - saving


def matched_fixed(mean_trials, p, confidence=.95):
    """Fixed-size experiment with N drawn independently before the first trial."""
    if isinstance(mean_trials, str) or not 1 <= mean_trials <= 512:
        raise ValueError('matched fixed design requires a mean trial count in [1,512]')
    low = int(mean_trials)
    prob_high = mean_trials - low
    high = low + 1 if prob_high else low
    components = [(low, float(1-prob_high))]
    if prob_high:
        components.append((high, float(prob_high)))

    rows = []
    for n, weight in components:
        fixed, _ = analyze('fixed', 0, p, cap=n, confidence=confidence)
        for row in fixed:
            rows.append(dict(**row, component_weight=weight, mixed_mass=weight*row['mass']))

    def average(f):
        return fsum(row['mixed_mass']*f(row) for row in rows)

    summary = dict(n_low=low, n_high=high, prob_high=float(prob_high), target_cost=float(mean_trials),
                   mean_trials=average(lambda row: row['t']),
                   mass=average(lambda row: 1.0),
                   bias_proportion=average(lambda row: row['proportion'])-p,
                   mse_proportion=average(lambda row: (row['proportion']-p)**2))
    for name in ('fixed_cp','wald'):
        summary['cover_'+name] = average(lambda row: row[name+'_covers'])
        summary['length_'+name] = average(lambda row: row[name+'_hi']-row[name+'_lo'])
    return rows, summary

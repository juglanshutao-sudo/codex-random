"""Finite-horizon inference for iid Bernoulli trials, using only the standard library."""
import csv
import math
from fractions import Fraction
from functools import lru_cache

METHODS = ("cp", "mixture")
LIMIT = 500


@lru_cache(maxsize=512)
def log_combs(n):
    return tuple(math.log(math.comb(n, k)) for k in range(n + 1))


@lru_cache(maxsize=1024)
def central(n):
    return math.log(math.comb(2*n,n))


@lru_cache(maxsize=131072)
def log_marginal(n, s):
    # Jeffreys-prior path probability from the half-integer gamma identity.
    return (central(s) + central(n-s)
            - n*math.log(4) - log_combs(n)[s])


def log_add(x, y):
    if x < y:
        x, y = y, x
    return x if y == -math.inf else x + math.log1p(math.exp(y-x))


def log_weights(n, p):
    if p == 0 or p == 1:
        return [0.0 if s == n*p else -math.inf for s in range(n+1)]
    lp, lq = math.log(p), math.log1p(-p)
    return [v + s*lp + (n-s)*lq for s, v in enumerate(log_combs(n))]


def cdf_logs(weights):
    out = []
    acc = -math.inf
    for w in weights:
        acc = log_add(acc, w)
        out.append(acc)
    return out


def exact_miss(method, n, s, p, alpha):
    """Resolve near-equalities by reading decimal inputs as exact rationals."""
    p, alpha = Fraction(str(p)), Fraction(str(alpha))
    f = n-s
    if method == "mixture":
        marginal = Fraction(math.comb(2*s,s)*math.comb(2*f,f), 4**n*math.comb(n,s))
        return alpha*marginal > p**s * (1-p)**f
    def mass(k):
        return math.comb(n,k)*p**k*(1-p)**(n-k)
    left = sum(mass(k) for k in range(s+1))
    right = sum(mass(k) for k in range(s,n+1))
    return min(left, right)*2 < alpha


def classify(gap, method, n, s, p, alpha):
    if abs(gap) < 2e-11:
        return exact_miss(method, n, s, p, alpha)
    return gap > 0


def decisions(n, p, alpha):
    """Closed intervals include equality. Return decisions for all sufficient statistics."""
    logs = log_weights(n, p)
    left = cdf_logs(logs)
    right = cdf_logs(reversed(logs))[::-1]
    cp, mix = [], []
    for s in range(n+1):
        gap = math.log(alpha/2) - min(left[s], right[s])
        cp.append(classify(gap, "cp", n, s, p, alpha))
        ll = logs[s] - log_combs(n)[s]
        gap = math.log(alpha) + log_marginal(n,s) - ll
        mix.append(classify(gap, "mixture", n,s,p,alpha))
    return cp, mix


def cp_lower_logtail(n, s, p):
    """P_p[X >= s] on the lower endpoint's search bracket p <= s/n."""
    lp, lq = math.log(p), math.log1p(-p)
    # The mode lies at or below s, and the first retained mass is largest.
    base = log_combs(n)[s] + s*lp + (n-s)*lq
    total = term = 1.
    for k in range(s, n):
        term *= (n-k)/(k+1)*(p/(1-p))
        total += term
        if term == 0.:
            break
    return base + math.log(total)


def lower(method, n, s, alpha):
    if s == 0:
        return 0.
    lo, hi = 0., s/n
    marginal = log_marginal(n,s)
    for _ in range(110):
        p = (lo+hi)/2
        if p == lo or p == hi:
            break
        if method == "cp":
            excluded = cp_lower_logtail(n,s,p) < math.log(alpha/2)
        else:
            ll = s*math.log(p) + (n-s)*math.log1p(-p)
            excluded = marginal + math.log(alpha) > ll
        if excluded:
            lo = p
        else:
            hi = p
    return (lo+hi)/2


@lru_cache(maxsize=8192)
def interval(method, n, s, alpha):
    return lower(method,n,s,alpha), 1-lower(method,n,n-s,alpha)


def schedule(horizon, first, every):
    if not 1 <= first <= horizon <= LIMIT or every < 1:
        raise ValueError(f"require 1 <= first <= horizon <= {LIMIT} and every >= 1")
    return sorted(set(range(first, horizon+1, every)) | {horizon})


def propagate(live, p):
    return [a*(1-p) + b*p for a,b in zip(live+[0.], [0.]+live)]


def absorb(live, excluded):
    delta = math.fsum(m for m, miss in zip(live, excluded) if miss)
    for s, miss in enumerate(excluded):
        if miss:
            live[s] = 0.
    return delta


def evaluate(p, alpha, looks):
    """Absorb at own first miss and also observe mixture at the CP trigger."""
    horizon = looks[-1]
    cp_live, mix_live, full = [1.], [1.], [1.]
    common = []
    rows = []
    for n in range(1,horizon+1):
        cp_live = propagate(cp_live,p)
        mix_live = propagate(mix_live,p)
        full = propagate(full,p)
        if n not in looks:
            continue
        cp, mix = decisions(n,p,alpha)
        common_now = math.fsum(m for m, c, b in zip(cp_live, cp, mix)
                               if b and (c or n == horizon))
        common.append(common_now)
        rows.append(dict(n=n, cp_first=absorb(cp_live,cp), mixture_first=absorb(mix_live,mix),
                         mixture_at_cp_stop_mass=common_now,
                         cp_live=math.fsum(cp_live), mixture_live=math.fsum(mix_live)))
    out = dict(p=p, alpha=alpha, horizon=horizon, looks=len(looks),
               mixture_miss_at_cp_stop=math.fsum(common))
    for name, mask in zip(METHODS, (cp, mix)):
        ever = math.fsum(row[name+"_first"] for row in rows)
        out[name+"_ever"] = ever
        out[name+"_final_miss"] = math.fsum(m for m,e in zip(full,mask) if e)
        widths = (interval(name,horizon,s,alpha) for s in range(horizon+1))
        out[name+"_final_mean_width"] = math.fsum(m*(hi-lo) for m,(lo,hi) in zip(full,widths))
        if abs(ever + rows[-1][name+"_live"] - 1) > 5e-13:
            raise ArithmeticError("probability mass drift")
    return out, rows


def replay(bits, benchmark, alpha, looks):
    stops = {}
    s = 0
    for n, bit in enumerate(bits,1):
        s += int(bit)
        if n not in looks:
            continue
        row = dict(n=n,successes=s)
        for name, mask in zip(METHODS, decisions(n,benchmark,alpha)):
            miss = mask[s]
            if miss and name not in stops:
                stops[name] = n
            row[name+"_lo"],row[name+"_hi"] = interval(name,n,s,alpha)
            row[name+"_excludes"] = int(miss)
            row[name+"_stage"] = ("first" if n == stops.get(name) else
                                  "after" if name in stops else "before")
        yield row


def write_rows(file, rows):
    rows = iter(rows)
    first = next(rows)
    writer = csv.DictWriter(file, fieldnames=first, lineterminator="\n")
    writer.writeheader()
    writer.writerow(first)
    writer.writerows(rows)

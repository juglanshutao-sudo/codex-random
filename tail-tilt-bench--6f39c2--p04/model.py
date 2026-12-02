"""Exact PMF recursion and independent path sampling for a tilted Bernoulli sum."""
import hashlib
import random
from decimal import Decimal as D, localcontext

ONE = D(1)
ZERO = D(0)
ARMS = ("plain", "half", "matched", "double")


def mass_function(probabilities):
    mass = [ONE]
    for p in probabilities:
        nxt = [ZERO] * (len(mass) + 1)
        for count, prob in enumerate(mass):
            nxt[count] += prob * (1-p)
            nxt[count+1] += prob * p
        mass = nxt
    return mass


def tilt_factor(p, k):
    """Return exp(theta), with None denoting the limiting all-success proposal."""
    if k <= sum(p) or k > len(p):
        return ONE
    if k == len(p):
        return None

    def mean(factor):
        return sum(factor*a / (1-a+factor*a) for a in p)

    low, high = ONE, D(2)
    while mean(high) < k:
        low, high = high, 2*high
    for _ in range(84):
        mid = (low + high)/2
        if mean(mid) < k:
            low = mid
        else:
            high = mid
    return (low+high)/2


def factors(matched):
    if matched is None:
        return dict(zip(ARMS, (ONE, None, None, None)))
    return dict(zip(ARMS, (ONE, matched.sqrt(), matched, matched**2)))


def paired_tails(hit, miss):
    """Compute the large side as the complement of the independently summed small side."""
    small = min(hit, miss)
    with localcontext() as ctx:
        if small:
            ctx.prec += max(0, -small.adjusted())
        large = ONE - small
    return (small, large) if hit <= miss else (large, small)


def target_tails(mass, k):
    cut = max(0, k)
    return paired_tails(sum(mass[cut:], ZERO), sum(mass[:cut], ZERO))


def optimal_factor(p, k, mass):
    """Minimize log M2; its derivative increases as the sum of two variances."""
    if k <= 0 or k > len(p):
        return ONE
    if k == len(p):
        return None
    tail = mass[k:]

    def gradient(a):
        # Relative weights pi[k+j] / a**j avoid a common very small factor.
        denominator, excess = ZERO, ZERO
        for j in range(len(tail)-1, -1, -1):
            denominator = tail[j] + denominator/a
            excess = j*tail[j] + excess/a
        mean = sum(a*x/(1-x+a*x) for x in p)
        return mean - k - excess/denominator

    low, high = ONE, D(2)
    while gradient(high) < 0:
        low, high = high, high*2
    for _ in range(90):
        mid = (low+high)/2
        if gradient(mid) < 0:
            low = mid
        else:
            high = mid
    return (low+high)/2


def zero_probability(hit, miss, budget):
    with localcontext() as ctx:
        if 0 < hit < D(".5"):
            ctx.prec += max(0, -hit.adjusted())
        return miss**budget


def proposal(p, k, mass, tail, factor):
    if factor is None:
        return [ONE]*len(p), [ZERO]*len(p)+[tail], dict(
            theta="limit", proposal_hit=ONE, proposal_miss=ZERO,
            second_moment=tail**2, variance_single=ZERO)
    if factor == ONE:
        hit, miss = target_tails(mass, k)
        return p, [ONE]*len(mass), dict(
            theta=ZERO, proposal_hit=hit, proposal_miss=miss,
            second_moment=hit, variance_single=hit*miss)
    q = [factor*a / (1-a+factor*a) for a in p]
    # P(path)/Q(path)=Z / factor**count. Compute Z via its log normalizer.
    log_z = sum(((1-a+factor*a).ln() for a in p), ZERO)
    log_factor = factor.ln()
    weights = [(log_z-count*log_factor).exp() for count in range(len(mass))]
    hit = sum((m/w for i,(m,w) in enumerate(zip(mass, weights)) if i >= k), ZERO)
    miss = sum((m/w for i,(m,w) in enumerate(zip(mass, weights)) if i < k), ZERO)
    hit, miss = paired_tails(hit, miss)
    m2 = sum((m*w for i,(m,w) in enumerate(zip(mass, weights)) if i >= k), ZERO)
    # Center before summing so rare failures near a certain event survive subtraction.
    variance = miss*tail**2 + sum((m*(w-tail)**2/w for i,(m,w) in
                                   enumerate(zip(mass, weights)) if i >= k), ZERO)
    return q, weights, dict(theta=log_factor, proposal_hit=hit,
                            proposal_miss=miss, second_moment=m2,
                            variance_single=variance)


def trial_seed(seed, name, k, repeat):
    digest = hashlib.sha256(f"{seed}/{name}/{k}/{repeat}".encode()).digest()
    return int.from_bytes(digest[:8], "big")


def coins(q):
    thresholds = []
    fixed = q.count(ONE)
    for p in q:
        if 0 < p < 1:
            n,d = p.as_integer_ratio()
            cut, rem = divmod(n << 53, d)
            thresholds.append((cut,rem,d))
    return thresholds, fixed


def simulate(compiled, seed, budget, n):
    thresholds, fixed = compiled
    rng = random.Random(seed)
    hist = [0]*(n+1)
    for _ in range(budget):
        s = fixed
        for cut, rem, denominator in thresholds:
            u = rng.getrandbits(53)
            if u < cut or (u == cut and rem and rng.randrange(denominator) < rem):
                s += 1
        hist[s] += 1
    return hist


def describe(p_full, k_full, budget, repeats, seed, name, optimal=False):
    fixed = p_full.count(ONE)
    p = [x for x in p_full if 0 < x < 1]
    k = k_full-fixed
    mass = mass_function(p)
    tail, miss = target_tails(mass, k)
    result = dict(name=name, threshold=k_full, exact_tail=tail, exact_miss=miss, methods={})
    arms = factors(tilt_factor(p,k))
    if optimal:
        candidate = optimal_factor(p,k,mass)
        # At near certainty the minimizing parameter may be closer to zero than
        # the search tolerance. Retain the better attainable variance.
        candidates = (candidate, arms["matched"], ONE)
        arms["optimal"] = min(candidates, key=lambda a: proposal(p,k,mass,tail,a)[2]["variance_single"])
    for arm, factor in arms.items():
        q, weights, summary = proposal(p,k,mass,tail,factor)
        compiled = coins(q)
        estimates, trials = [], []
        for rep in range(repeats):
            rs = trial_seed(seed,name,k_full,rep)
            hist = simulate(compiled,rs,budget,len(p))
            hits = sum(hist[max(0,k):])
            estimate = sum((v*weights[i] for i,v in enumerate(hist) if i >= k),ZERO)/budget
            if factor is None:
                estimate = tail
            estimates.append(estimate)
            trials.append(dict(seed=str(rs), hits=hits, estimate=estimate,
                               counts={str(i+fixed):c for i,c in enumerate(hist) if c}))
        mean = estimates[0] if min(estimates)==max(estimates) else sum(estimates)/repeats
        sd = (sum((v-mean)**2 for v in estimates)/(repeats-1)).sqrt()
        se = (summary["variance_single"]/budget).sqrt()
        summary.update(theory_se=se, theory_rse=se/tail if tail else None,
                       theory_zero=zero_probability(summary["proposal_hit"],summary["proposal_miss"],budget),
                       observed_zero=D(sum(t["hits"]==0 for t in trials))/repeats,
                       observed_mean=mean, observed_bias=mean-tail,
                       relative_bias=(mean-tail)/tail if tail else None,
                       observed_sd=sd, sd_over_theory=sd/se if se else None,
                       observed_rmse=(sum((v-tail)**2 for v in estimates)/repeats).sqrt(),
                       trials=trials)
        result["methods"][arm] = summary
    plain = result["methods"]["plain"]["theory_se"]
    ratio = result["methods"]["matched"]["theory_se"]/plain if plain else None
    eligible = D("1e-8") <= tail <= D("1e-3")
    result.update(se_ratio=ratio, in_band=eligible,
                  passes=ratio <= D(".25") if eligible else None)
    if optimal:
        matched_se = result["methods"]["matched"]["theory_se"]
        opt_se = result["methods"]["optimal"]["theory_se"]
        result["optimal_se_reduction"] = (matched_se-opt_se)/matched_se if matched_se else None
    return result

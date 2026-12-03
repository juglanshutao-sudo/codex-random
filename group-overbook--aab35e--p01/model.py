"""Exact finite booking decisions for independent groups with exchangeable members."""
from dataclasses import dataclass, replace
from decimal import Context, Decimal, getcontext, localcontext
from fractions import Fraction
from functools import cache
from math import isfinite, prod


@dataclass(frozen=True)
class Scenario:
    capacity: int = 40
    low: int = 34
    high: int = 60
    p: float = .84
    rho: float = .25
    group: int = 5
    groups: tuple = ()
    empty: float = 1
    excess: float = 5
    family: str = "beta"

    def __post_init__(self):
        if self.family not in ("beta","shared"):
            raise ValueError("family 须为 beta 或 shared")
        for key, floor in (("capacity", 0), ("low", 0), ("high", 0), ("group", 1)):
            v = getattr(self, key)
            if type(v) is not int or not floor <= v <= 200:
                raise ValueError(f"{key} 须为 {floor} 至 200 的整数")
        if self.low > self.high:
            raise ValueError("候选下限须小于或等于上限")
        for key, upper in (("p", 1), ("rho", 1), ("empty", 1e12), ("excess", 1e12)):
            v = getattr(self, key)
            if type(v) not in (float, int) or not 0 <= v <= upper or not isfinite(v):
                raise ValueError(f"{key} 须为 0 至 {upper:g} 的有限数")
        if not isinstance(self.groups, (list, tuple)) or any(type(g) is not int or not 1 <= g <= 200 for g in self.groups):
            raise ValueError("显式组序列的各项须为 1 至 200 的整数")
        if self.groups and sum(self.groups) < max(self.capacity, self.high):
            raise ValueError("显式组序列须覆盖候选上限与订满基线")

    def schedule(self):
        return self.groups or (self.group,) * (max(self.capacity, self.high)//self.group + 1)


def next_block(pmf, p, rho):
    """Pólya predictive recurrence including rho=0 and the all-or-none limit."""
    n = len(pmf) - 1
    if n == 0:
        return [1-p, p]
    den = (1-rho) + n*rho
    out = [0] * (n+2)
    for k, mass in enumerate(pmf):
        out[k] += mass * (((1-p)*(1-rho) + (n-k)*rho)/den)
        out[k+1] += mass * ((p*(1-rho) + k*rho)/den)
    return out


def convolve(left, right):
    if len(left) == 1:
        return right.copy()
    out = [0] * (len(left)+len(right)-1)
    for i, a in enumerate(left):
        if a:
            for j, b in enumerate(right):
                out[i+j] += a*b
    return out


def sequence(s):
    p, rho = Decimal(str(s.p)), Decimal(str(s.rho))
    yield 0, [1], [1], []
    whole, sizes, independent = [1], [], [1]
    n = 0
    for group in s.schedule():
        partial = [1]
        individual = [1]
        for size in range(1, group+1):
            if n >= max(s.capacity, s.high):
                return
            n += 1
            if s.family == "shared":
                # Group-level selector: iid Bernoulli trials, or one shared trial.
                individual = next_block(individual,p,0)
                partial = [(1-rho)*v for v in individual]
                partial[0] += rho*(1-p)
                partial[-1] += rho*p
            else:
                partial = next_block(partial,p,rho)
            independent = next_block(independent, p, 0)
            joint = convolve(whole, partial)
            yield n, joint, independent, [*sizes, size]
        whole = joint
        sizes.append(group)


def scores(pmf, s):
    under, over = pmf[:s.capacity], pmf[s.capacity+1:]
    vacant = sum(((s.capacity-k)*m for k,m in enumerate(under)), Decimal(0))
    spill = sum((d*m for d,m in enumerate(over, 1)), Decimal(0))
    return dict(prob_empty=sum(under), prob_exact=pmf[s.capacity] if s.capacity < len(pmf) else 0,
                prob_over=sum(over), expected_empty=vacant, expected_over=spill,
                loss=Decimal(str(s.empty))*vacant+Decimal(str(s.excess))*spill)


def public_number(value):
    # Keep scientific-notation text available for the open tails of binary64.
    if isinstance(value, Decimal) and value and value.adjusted() < -300:
        return value
    return float(value)


def public_row(row):
    return {key: (value if key in ("bookings","sizes") else
                  [public_number(m) for m in value] if key == "pmf" else public_number(value))
            for key,value in row.items()}


def solve(s):
    # Resolve changes around a unit-sized baseline even when an input rate or
    # cost is subnormal. Include guard digits for the at-most-200 trials.
    values = (s.p, s.rho, s.empty, s.excess)
    small_exponent = min((Decimal(str(v)).adjusted() for v in values if v), default=0)
    precision = max(50, 50 - small_exponent)
    with localcontext(Context(prec=precision, Emin=-999999, Emax=999999)):
        return _solve(s)


def _exact_near_regrets(s, rows):
    """Recover differences before rounding to Decimal. Only evaluate ambiguous rows.

    Use a common integer denominator per block and keep just the shorter tail
    needed for expected shortfall. The loss of a completed prefix is invariant
    to ordering of its completed groups, so their block polynomials can be reused.
    """
    p, rho, empty, excess = (Fraction(str(v)) for v in (s.p, s.rho, s.empty, s.excess))
    capacity = s.capacity
    last = rows[-1]["bookings"]
    use_arrivals = capacity <= last - capacity
    cutoff = capacity if use_arrivals else max(0, last - capacity)
    probability = p if use_arrivals else 1-p
    a, b = probability.as_integer_ratio()
    r, d = rho.as_integer_ratio()

    @cache
    def block(n):
        """Integer PMF numerators for k < cutoff and their common denominator."""
        if n == 1 or r == d:
            weights = [b-a] + [0]*min(n, cutoff-1)
            if n < cutoff:
                weights[n] = a
            return weights, b
        shared = s.family == "shared" and r != 0
        if shared or r == 0:
            # Binomial term; the shared model then adds a mass at each endpoint.
            left, right, step = a, b-a, 0
            denominator = b**n
            first = right**n
        else:
            # Cleared-denominator rising factorials of the beta-binomial.
            left, right, step = a*(d-r), (b-a)*(d-r), b*r
            denominator = prod(left+right+j*step for j in range(n))
            first = prod(right+j*step for j in range(n))
        weights = [first]
        for k in range(min(n,cutoff-1)):
            weights.append(weights[-1]*(n-k)*(left+k*step) //
                           ((k+1)*(right+(n-k-1)*step)))
        if shared:
            weights = [w*(d-r) for w in weights]
            unit = denominator//b
            weights[0] += r*(b-a)*unit
            if n < cutoff:
                weights[n] += r*a*unit
            denominator *= d
        return weights, denominator

    @cache
    def prefix(sizes):
        if not sizes:
            return [1], 1
        prev, den = prefix(sizes[:-1])
        weights, divisor = block(sizes[-1])
        out = [0]*min(cutoff,len(prev)+len(weights)-1)
        for i,v in enumerate(prev):
            if v:
                for j in range(min(len(weights), len(out)-i)):
                    out[i+j] += v*weights[j]
        return out, den*divisor

    losses = []
    for row in rows:
        n = row["bookings"]
        mean = n*p
        if n <= capacity:
            loss = empty*(capacity-mean)
        elif capacity == 0:
            loss = excess*mean
        else:
            limit = capacity if use_arrivals else n-capacity
            pmf, den = prefix(tuple(row["sizes"]))
            shortfall = Fraction(sum((limit-k)*w for k,w in enumerate(pmf[:limit])),den)
            linear = excess*(mean-capacity) if use_arrivals else empty*(capacity-mean)
            loss = linear+(empty+excess)*shortfall
        losses.append(loss)
    minimum = min(losses)
    for row, loss in zip(rows, losses):
        difference = loss-minimum
        row["policy_regret"] = Decimal(difference.numerator)/Decimal(difference.denominator)


def _solve(s):
    rows = []
    for n, pmf, indie, sizes in sequence(s):
        if not (s.low <= n <= s.high or n == s.capacity):
            continue
        row = dict(bookings=n, sizes=sizes, pmf=pmf, **scores(pmf,s), independent_loss=scores(indie,s)["loss"])
        if n == s.capacity:
            full = row
        if s.low <= n <= s.high:
            rows.append(row)

    def winners(key):
        minimum = min(r[key] for r in rows)
        return [r["bookings"] for r in rows if r[key] - minimum <= Decimal("1e-12") * r[key]]

    best, independent_best = winners("loss"), winners("independent_loss")
    minimum = min(r["loss"] for r in rows)
    true_indie = rows[independent_best[0]-s.low]["loss"]
    for row in rows:
        row["policy_regret"] = row["loss"] - minimum
    # Treat very close nonzero *absolute losses* as ambiguous even if their
    # Decimal encodings differ slightly. Leave the documented relative tie rule intact.
    if minimum and 0 < s.p < 1:
        ambiguity = minimum.scaleb(22-getcontext().prec)
        ambiguous = [row for row in rows if row["policy_regret"] <= ambiguity]
        if len(ambiguous) > 1:
            _exact_near_regrets(s, ambiguous)
    return dict(rows=[public_row(row) for row in rows], best=best, independent_best=independent_best,
                best_loss=public_number(minimum), independent_true_loss=public_number(true_indie),
                regret=public_number(rows[independent_best[0]-s.low]["policy_regret"]), full=public_row(full))

def cross_scores(s, solved=None):
    """Evaluate the smallest tied choice from each family under BOTH true families."""
    results = {s.family: solve(s) if solved is None else solved}
    other = "shared" if s.family == "beta" else "beta"
    results[other] = solve(replace(s,family=other))
    out = []
    for truth in ("beta","shared"):
        current = results[truth]
        minimum = current["best_loss"]
        for chosen in ("beta","shared"):
            n = results[chosen]["best"][0]
            row = current["rows"][n-s.low]
            loss, regret = row["loss"], row["policy_regret"]
            out.append(dict(true_family=truth, chosen_family=chosen, chosen_bookings=n,
                            true_best_bookings="|".join(map(str,current["best"])),
                            executed_loss=loss,true_minimum=minimum,regret=regret))
    return out

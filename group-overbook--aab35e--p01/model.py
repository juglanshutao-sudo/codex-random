"""Exact finite booking decisions for independent groups with exchangeable members."""
from dataclasses import dataclass
from math import fsum, isclose, isfinite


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

    def __post_init__(self):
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
    out = [0.] * (n+2)
    for k, mass in enumerate(pmf):
        out[k] += mass * (((1-p)*(1-rho) + (n-k)*rho)/den)
        out[k+1] += mass * ((p*(1-rho) + k*rho)/den)
    return out


def convolve(left, right):
    if len(left) == 1:
        return right.copy()
    out = [0.] * (len(left)+len(right)-1)
    for i, a in enumerate(left):
        if a:
            for j, b in enumerate(right):
                out[i+j] += a*b
    return out


def sequence(s):
    yield 0, [1.], [1.], []
    whole, sizes, independent = [1.], [], [1.]
    n = 0
    for group in s.schedule():
        partial = [1.]
        for size in range(1, group+1):
            if n >= max(s.capacity, s.high):
                return
            n += 1
            partial = next_block(partial, s.p, s.rho)
            independent = next_block(independent, s.p, 0)
            joint = convolve(whole, partial)
            yield n, joint, independent, [*sizes, size]
        whole = joint
        sizes.append(group)


def scores(pmf, s):
    under, over = pmf[:s.capacity], pmf[s.capacity+1:]
    vacant = fsum((s.capacity-k)*m for k,m in enumerate(under))
    spill = fsum(d*m for d,m in enumerate(over, 1))
    return dict(prob_empty=fsum(under), prob_exact=pmf[s.capacity] if s.capacity < len(pmf) else 0.,
                prob_over=fsum(over), expected_empty=vacant, expected_over=spill,
                loss=s.empty*vacant+s.excess*spill)


def solve(s):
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
        return [r["bookings"] for r in rows if isclose(r[key], minimum, rel_tol=1e-12, abs_tol=0)]

    best, independent_best = winners("loss"), winners("independent_loss")
    minimum = min(r["loss"] for r in rows)
    true_indie = rows[independent_best[0]-s.low]["loss"]
    return dict(rows=rows, best=best, independent_best=independent_best, best_loss=minimum,
                independent_true_loss=true_indie, regret=true_indie-minimum, full=full)

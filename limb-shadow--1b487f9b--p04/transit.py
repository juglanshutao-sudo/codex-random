"""A radial stellar transit integral and a separate uniform-disc inversion."""
from dataclasses import dataclass
from math import acos, atan2, cos, expm1, fsum, isfinite, log1p, pi, sin, sqrt


def geometry(z, k):
    if z >= 1 + k:
        return 'external_contact' if z == 1 + k else 'outside'
    if z == 0:
        return 'concentric'
    if z == abs(1-k):
        return 'internal_contact'
    if z < abs(1-k):
        return 'planet_inside' if k < 1 else 'star_inside'
    return 'partial'


def _segment(angle):
    # At tangency subtracting sin(a)*cos(a) from a destroys significant digits.
    if angle < .01:
        t = angle*angle
        return angle*t*(2/3 - t*(2/15 - t*4/315))
    return angle - sin(angle)*cos(angle)


def uniform_depth(z, k):
    """Exact area of the lens divided by pi, including both containment cases."""
    if z >= 1 + k or k == 0:
        return 0.
    if z <= abs(1-k):
        return min(1., k*k)
    v = sqrt(max(0., (1+k-z)*(1+k+z)*(z+1-k)*(z+k-1)))
    star_angle = atan2(v, z*z+(1-k)*(1+k))
    planet_angle = atan2(v, z*z+(k-1)*(k+1))
    return (_segment(star_angle) + k*k*_segment(planet_angle))/pi


def central_depth(k, u):
    q = min(1., k*k)
    bright = 1. if q == 1 else -expm1(1.5*log1p(-q))
    return ((1-u)*q + 2*u*bright/3)/(1-u/3)


def _ring_angle(r, z, k):
    if r+z <= k:
        return 2*pi
    if z == 0 or r == 0 or abs(r-z) >= k:
        return 0.
    c = (r*r + (z-k)*(z+k))/(2*r*z)
    return 2*acos(max(-1., min(1., c)))


def ring_depth(z, k, u, n=64):
    """Composite Simpson rule after a cosine map on each geometric interval."""
    if z >= 1+k:
        return 0.
    if k >= z+1:
        return 1.
    cuts = sorted({0., 1., min(1., abs(z-k)), min(1., z+k)})

    def interval(a, b):
        if _ring_angle((a+b)/2, z, k) == 0.:
            return 0.
        h = pi/n
        values = []
        for j in range(1, n):
            t = j*h
            r = a + (b-a)*sin(t/2)**2
            jac = (b-a)*sin(t)/2
            intensity = 1-u + u*sqrt(max(0., (1-r)*(1+r)))
            values.append((2 if j % 2 == 0 else 4)*intensity*r*_ring_angle(r,z,k)*jac)
        return h*fsum(values)/3
    return fsum(interval(a,b) for a,b in zip(cuts, cuts[1:]))/(pi*(1-u/3))


@dataclass(frozen=True)
class Radius:
    value: float | None
    low: float
    high: float | None


def infer_uniform(z, depth):
    """Allowed radius ratios k>=0. None as an upper bound means unbounded."""
    if depth <= 0.:
        upper = max(0., z-1.)
        return Radius(0. if upper == 0 else None, 0., upper)
    if depth >= 1.:
        return Radius(None, 1.+z, None)
    if z+sqrt(depth) <= 1.:
        k = sqrt(depth)
        return Radius(k,k,k)
    a, b = max(0., z-1.), z+1.
    for _ in range(64):
        m = (a+b)/2
        if uniform_depth(z,m) < depth:
            a = m
        else:
            b = m
    k = (a+b)/2
    return Radius(k,k,k)


def validate(k, b, u, n):
    if not all(isfinite(v) for v in (k,b,u)):
        raise ValueError('k、b、u 必须是有限数')
    if not 0 < k <= 1 or not 0 <= b <= 4 or not 0 <= u <= 1:
        raise ValueError('输入范围为 0 < k ≤ 1、0 ≤ b ≤ 4、0 ≤ u ≤ 1')
    if not isinstance(n,int) or n < 8 or n > 4096 or n % 2:
        raise ValueError('每段 Simpson 区间数须为 8 至 4096 的偶数')


def measure(k, b, u, n):
    validate(k,b,u,n)
    depth = ring_depth(b,k,u,n)
    radius = infer_uniform(b,depth)
    naive = sqrt(depth)
    return dict(k=k,b=b,u=u,n=n,geometry=geometry(b,k),depth=depth,
                uniform_depth=uniform_depth(b,k),sqrt_depth=naive,
                naive_bias_pct=100*(naive/k-1) if depth else None,
                inferred_k=radius.value,k_low=radius.low,k_high=radius.high,
                bias_pct=100*(radius.value/k-1) if radius.value is not None else None)

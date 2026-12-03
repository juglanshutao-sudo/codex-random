"""A radial stellar transit integral and a separate uniform-disc inversion."""
from dataclasses import dataclass
from sys import float_info
from math import acos, asin, atan2, cos, expm1, fsum, isfinite, log1p, pi, sin, sqrt, ulp


def geometry(z,k):
    # At possible external contact 1 <= z <= 2, z-1 is exact in binary64.
    if z > 1 and z-1 >= k:
        return 'external_contact' if z-1 == k else 'outside'
    if z == 0:
        return 'concentric'
    inner = fsum((z,k,-1.)) if k<=1 else fsum((z,1.,-k))
    if inner == 0:
        return 'internal_contact'
    if inner < 0:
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
    if (z > 1 and z-1 >= k) or k == 0:
        return 0.
    if (k <= 1 and k <= 1-z) or (k >= 1 and z <= k-1):
        return min(1., k*k)
    last = z+(k-1) if k > .5 else k+(z-1)
    v = sqrt(max(0., k-(z-1))) * sqrt(1+k+z) * sqrt(max(0., z+(1-k))) * sqrt(max(0., last))
    star_angle = atan2(v, z*z+(1-k)*(1+k))
    p_dot = z*z+(k-1)*(k+1) if k > .5 else (z-1)*(z+1)+k*k
    planet_angle = atan2(v,p_dot)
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


def _limb_crescent_depth(z,k,u,n):
    """Factor out lens area and average mu using scaled inward stellar distance."""
    area = uniform_depth(z,k)
    if u == 0 or area == 0:
        return area
    outside = z-1.
    width = k-outside
    # q is distance inward from r=1. Integrate t=q/width over [0,1].
    # Each ring's arc is 4 asin(sqrt((width-q)*(k+outside+q)/(4*r*z))).
    scale = sqrt(width)*sqrt(2*k)/2
    weights, moments = [],[]
    for j in range(1,n):
        phase = pi*j/n
        t = sin(phase/2)**2
        q = width*t
        r = 1-q
        shape = sqrt((1-t)*((k+outside+q)/(2*k))/(r*z))
        arg = scale*shape
        correction = asin(arg)/arg if arg else 1.
        weight = (2 if j%2 == 0 else 4)*sin(phase)*r*shape*correction
        weights.append(weight)
        moments.append(weight*sqrt(q*(2-q)))
    mu = fsum(moments)/fsum(weights)
    return area*((1-u)+u*mu)/(1-u/3)


def radial_quadrature(z, k, u, n=64):
    """Composite Simpson rule after a cosine map on each geometric interval."""
    if z > 1 and z-1 >= k:
        return 0.
    if k >= 1 and z <= k-1:
        return 1.
    if z >= 1 and (k-(z-1) < .01*k or k < .0001):
        return _limb_crescent_depth(z,k,u,n)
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


def _integrate_part(a, b, n, func):
    """Cosine-mapped Simpson quadrature with zero endpoint Jacobians."""
    if b <= a:
        return 0.
    h = pi/n
    terms = []
    for j in range(1, n):
        t = j*h
        x = a+(b-a)*sin(t/2)**2
        terms.append((2 if j%2 == 0 else 4)*sin(t)*func(x))
    return (b-a)*h*fsum(terms)/6


def _local_depth(z,k,u,n):
    # Integrate in planet-radius units. Small arc angles never enter the calculation.
    top = min(1., (1-z)/k)
    cuts = [-1.,top]
    if z and k > 1-z:
        switch = (((1-z)/k)*(1+z)-k)/(2*z)
        if -1 < switch < top:
            cuts.insert(1,switch)

    def column(t):
        star_sq = max(0., ((1-z)-k*t)*((1+z)+k*t))
        star = sqrt(star_sq)
        if star == 0:
            return 0.
        h = min(sqrt(max(0.,(1-t)*(1+t))), star/k)
        arg = min(1., k*h/star)
        ratio = asin(arg)/arg if arg else 1.
        integral = h*star*(sqrt(max(0.,(1-arg)*(1+arg)))+ratio)
        return 2*(1-u)*h+u*integral

    return k*k*fsum(_integrate_part(a,b,n,column) for a,b in zip(cuts,cuts[1:]))/(pi*(1-u/3))


def _near_full_visible(z,k,u,n):
    # q is distance inward from the stellar limb; q stays resolved even when 1-q rounds to 1.
    inner = max(0.,(1-k)-z)
    outer = min(1.,(1-k)+z)
    area = inner*(2-inner)
    annulus = ((1-u)*area+(2*u/3)*area*sqrt(area))/(1-u/3)
    if z == 0 or outer <= inner:
        return annulus

    def visible(q):
        r = 1-q
        opposite = (((q-(1-k))/z)*(k+r)-z)/(2*r)
        angle = 2*acos(max(-1.,min(1.,opposite)))
        return (1-u+u*sqrt(q*(2-q)))*r*angle

    return annulus+_integrate_part(inner,outer,n,visible)/(pi*(1-u/3))


def flux_pair(z,k,u,n=64):
    """Return (lost, visible) flux. Geometry determines physical endpoints."""
    if z > 1 and z-1 >= k:
        return 0.,1.
    if k >= 1 and z <= k-1:
        return 1.,0.
    if k > .9 and z < .1:
        if u == 0 and k <= 1-z:
            return k*k,(1-k)*(1+k)
        visible = _near_full_visible(z,k,u,n)
        return 1-visible,visible
    if u == 0:
        d = uniform_depth(z,k)
    elif z == 0:
        d = central_depth(k,u)
    elif k < .0001 and z < 1:
        d = _local_depth(z,k,u,n)
    else:
        d = radial_quadrature(z,k,u,n)
    return d,1-d


def ring_depth(z,k,u,n=64):
    return flux_pair(z,k,u,n)[0]


@dataclass(frozen=True)
class Radius:
    value: float | None
    low: float
    high: float | None


def infer_uniform(z, depth):
    """Allowed radius ratios k>=0. None as an upper bound means unbounded."""
    if not 0 <= depth <= 1:
        raise ValueError('中点深度超出物理范围')
    if depth == 0.:
        upper = max(0., z-1.)
        return Radius(0. if upper == 0 else None, 0., upper)
    if depth == 1.:
        return Radius(None, 1.+z, None)
    if sqrt(depth) <= 1-z:
        k = sqrt(depth)
        return Radius(k,k,k)
    a = max(0., z-1.)
    b = min(1+z,max(2*a,a+2*sqrt(depth)))
    while b < 1+z and uniform_depth(z,b) < depth:
        b = min(1+z,2*b)
    for _ in range(64):
        m = (a+b)/2
        if uniform_depth(z,m) < depth:
            a = m
        else:
            b = m
    # A tiny lens can change substantially between consecutive float radii.
    # Keep the enclosing bracket if no binary64 value reproduces the depth.
    k = min((a,b),key=lambda trial: abs(uniform_depth(z,trial)-depth))
    if abs(uniform_depth(z,k)-depth) > max(1e-7*depth,2*ulp(depth)):
        return Radius(None,a,b)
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
    geo = geometry(b,k)
    depth,visible = flux_pair(b,k,u,n)
    full = k >= 1 and b <= k-1
    numeric_limit = (geo not in ('outside','external_contact') and not full and
                     (not 0 < depth < 1 or depth < float_info.min))
    radius = None if numeric_limit else infer_uniform(b,depth)
    if numeric_limit:
        status = 'precision_limit'
    elif radius.value is None and 0 < depth < 1:
        status = 'radius_precision_limit'
    elif full:
        status = 'full_coverage_interval'
    elif depth == 0:
        status = 'zero_depth_interval'
    else:
        status = 'unique'
    naive = sqrt(depth) if not numeric_limit else None
    value = radius.value if radius else None
    return dict(k=k,b=b,u=u,n=n,geometry=geo,inference_status=status,depth=depth,
                visible_flux=visible,uniform_depth=uniform_depth(b,k),sqrt_depth=naive,
                naive_bias_pct=100*(naive/k-1) if naive else None,
                inferred_k=value,k_low=radius.low if radius else None,
                k_high=radius.high if radius else None,
                bias_pct=100*(value/k-1) if value is not None else None)

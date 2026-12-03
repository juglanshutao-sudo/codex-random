"""Terminal bounds on the exact real geometry defined by the binary64 inputs."""
import math
from fractions import Fraction as Q


def norm_upper(x, y):
    """Round a rational vector's norm upwards with an ~80-bit relative grid."""
    squared = x*x + y*y
    if not squared:
        return Q(0)
    exponent = (squared.numerator.bit_length() - squared.denominator.bit_length()) // 2
    unit = Q(2) ** (exponent - 80)
    scaled = squared / (unit*unit)
    i = math.isqrt(scaled.numerator // scaled.denominator)
    if i*i != scaled:
        i += 1
    return i*unit


def cut(sites, point):
    """Build one global affine minorant and one feasible cost upper bound."""
    intercept = upper = gx = gy = mass = Q(0)
    for x, y, weight in sites:
        dx, dy = point[0]-x, point[1]-y
        distance = norm_upper(dx,dy)
        if distance == 0:
            mass += weight
            continue
        upper += weight*distance
        # Each vector (dx,dy)/distance lies in the unit ball.
        factor = weight/distance
        gx += factor*dx
        gy += factor*dy
        intercept += factor*(dx*dx + dy*dy)
    size = norm_upper(gx,gy)
    if size and mass:
        shrink = 1-min(Q(1), mass/size)
        gx *= shrink
        gy *= shrink
    # The affine minorant attains its minimum on the hull at an input site.
    shift = min(gx*(x-point[0]) + gy*(y-point[1]) for x,y,w in sites)
    return max(Q(0), intercept+shift), upper


def outward(value, direction):
    f = float(value)
    if (Q(f)-value)*direction < 0:
        f = math.nextafter(f, math.copysign(math.inf,direction))
    if not math.isfinite(f):
        raise ValueError("audit output exceeds floating-point range; rescale units")
    return f


def end_audit(cloud, offset, world, tolerance):
    sites = [(Q(x),Q(y),Q(w)) for x,y,w in cloud.original_rows]
    total = sum(w for x,y,w in sites)
    sites = [(x,y,w/total) for x,y,w in sites]
    split = tuple(Q(o)+Q(v) for o,v in zip(cloud.origin,offset))
    world = tuple(Q(x) for x in world)
    bounds = {"split":cut(sites,split)}
    bounds["world"] = bounds["split"] if split == world else cut(sites,world)
    lower = max(a for a,b in bounds.values())
    result = {}
    for name,(own,upper) in bounds.items():
        gap = (upper-lower)/Q(cloud.unit)
        result[name] = dict(lower=outward(lower,-1), upper=outward(upper,1),
                            own_cut_gap_over_scale=outward((upper-own)/Q(cloud.unit),1),
                            gap_over_scale=outward(gap,1), certified=gap <= Q(tolerance))
    return result

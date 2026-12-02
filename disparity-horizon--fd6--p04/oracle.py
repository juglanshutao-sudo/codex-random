"""Population oracle, independent of the depth-set implementation; all units in sigma."""
from math import ceil, erfc, floor, sqrt
from statistics import NormalDist

Z = NormalDist().inv_cdf(.975)


def mass(lo, hi, mean, sd):
    a, b = (lo-mean)/(sd*sqrt(2)), (hi-mean)/(sd*sqrt(2))
    if b <= 0:
        return (erfc(-b)-erfc(-a)) / 2
    return (erfc(a)-erfc(b)) / 2


def population(r, bias, sd, h, phase, method):
    """Return unconditional probabilities. Discrete sum omits <2e-43 tail mass."""
    mu = r + bias
    radius = Z + (h/2 if method == "expanded" else 0)
    result = dict(hit=0., empty=0., withheld=0., unbounded=0., finite=0.)
    if h:
        origin = r - phase*h
        kmin = floor((mu-14*sd-origin)/h)
        kmax = ceil((mu+14*sd-origin)/h)
        for k in range(kmin, kmax+1):
            y = origin + k*h
            p = mass(y-h/2, y+h/2, mu, sd)
            if method == "delta":
                shape = "finite" if y > 0 else "withheld"
                hit = y > 0 and abs(y*(y-r)) <= Z*r
            else:
                shape = "empty" if y <= -radius else "unbounded" if y <= radius else "finite"
                hit = abs(y-r) <= radius
            result[shape] += p
            result["hit"] += p if hit else 0.
        return result
    if method != "delta":
        result.update(hit=mass(r-Z,r+Z,mu,sd), empty=mass(-float("inf"),-Z,mu,sd),
                      unbounded=mass(-Z,Z,mu,sd), finite=mass(Z,float("inf"),mu,sd))
        return result
    # Delta covers when y>0 and -Z*r <= y*(y-r) <= Z*r.
    upper = (r + sqrt(r*r + 4*Z*r))/2
    result["hit"] = mass(0, upper, mu, sd)
    if r > 4*Z:
        root = sqrt(r*r - 4*Z*r)
        result["hit"] -= mass((r-root)/2, (r+root)/2, mu, sd)
    result["withheld"] = mass(-float("inf"),0,mu,sd)
    result["finite"] = mass(0,float("inf"),mu,sd)
    return result

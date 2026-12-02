"""Ertl's improved raw estimator (2017, Algorithm 6) for a finite register width."""
import math

from sketch import M, P


def sigma(x):
    if x == 1:
        return math.inf
    weight = 1
    total = x
    while True:
        x *= x
        updated = total + weight*x
        if updated == total:
            return total
        total = updated
        weight *= 2


def tau(x):
    if x == 0 or x == 1:
        return 0.0
    weight = 1.0
    total = 1.0-x
    while True:
        x = math.sqrt(x)
        weight *= 0.5
        updated = total - weight*(1.0-x)**2
        if updated == total:
            return total/3
        total = updated


def ertl(registers, width):
    """Return a finite point estimate or None when all ranks have saturated."""
    if not P < width <= 64 or len(registers) != M:
        raise ValueError("expected 64 registers and hash width 7..64")
    q = width-P
    hist = [0]*(q+2)
    for rank in registers:
        if not 0 <= rank <= q+1:
            raise ValueError("rank exceeds finite hash width")
        hist[rank] += 1
    if hist[q+1] == M:
        return None
    if hist[0] == M:
        return 0.0
    z = M*tau(1-hist[q+1]/M)
    for rank in range(q, 0, -1):
        z = 0.5*(z+hist[rank])
    z += M*sigma(hist[0]/M)
    return M*M / (2*math.log(2)*z)

"""Check disparity-tail numerics against quadrature that does not use a grid or FFT."""
import csv
import sys
import numpy as np
from scipy.integrate import quad
from scipy.optimize import brentq
from scipy.special import betainc, betaincinv
from intervals import GRID, Posterior, beta_difference


def exact_quantile(a0, b0, a1, b1, q):
    def cdf(d):
        x0 = np.clip(-d, 0, 1)
        x1 = np.clip(1-d, 0, 1)
        lo, hi = betainc(a0, b0, [x0, x1])
        def integrand(u):
            return betainc(a1, b1, np.clip(betaincinv(a0, b0, u)+d, 0, 1))
        mid = quad(integrand, lo, hi, epsabs=5e-10, limit=160)[0]
        return mid + 1-hi
    return brentq(lambda d: cdf(d)-q, -1., 1., xtol=2e-10)


def cases():
    for a0, b0, a1, b1 in [(1,1,1,1), (.5,10.5,.5,10.5), (8.4,2.6,2.25,12.75),
                            (.02,11.98,9.98,2.02), (45.5,35.5,53.5,27.5)]:
        def params(a, b):
            return Posterior(np.array([round(100*a)]), np.array([round(100*b)]), None, None)
        lo, hi = (v.item() for v in beta_difference(params(a0,b0), params(a1,b1)))
        qlo, qhi = (exact_quantile(a0,b0,a1,b1,q) for q in [.025, .975])
        if (a0,b0,a1,b1) == (1,1,1,1):
            assert abs(qhi - (1-np.sqrt(.05))) < 1e-8
        assert -1e-8 <= qlo-lo <= 2/GRID+1e-8 and -1e-8 <= hi-qhi <= 2/GRID+1e-8
        yield a0,b0,a1,b1,lo,hi,qlo,qhi


if __name__ == "__main__":
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow("a0 b0 a1 b1 lower upper quadrature_lower quadrature_upper".split())
    writer.writerows(cases())

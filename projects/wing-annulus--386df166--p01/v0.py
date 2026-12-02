"""Independent midpoint quadrature over radial surface brightness, in FWHM units."""
import json
from math import expm1, log, pi


def probe(beta, steps=10000):
    alpha = 1 / (2 * expm1(log(2) / beta)**0.5)
    def integrate(lo, hi):
        dr = (hi - lo) / steps
        total = 0.0
        for i in range(steps):
            r = lo + (i + 0.5) * dr
            surface = (beta-1) / (pi*alpha**2) * (1+(r/alpha)**2)**(-beta)
            total += 2*pi*r*surface*dr
        return total
    def enclosed(r):
        return 1 - (1 + (r/alpha)**2)**(1-beta)
    numerical = integrate(0, 1) - integrate(1.5, 2.5)/4
    analytic = enclosed(1) - (enclosed(2.5)-enclosed(1.5))/4
    return dict(beta=beta, numerical=numerical, analytic=analytic,
                absolute_error=abs(analytic-numerical))


if __name__ == '__main__':
    rows = [probe(beta) for beta in (1.8, 2.5, 4.765)]
    print(json.dumps(rows, indent=2))
    assert max(row['absolute_error'] for row in rows) < 1e-6

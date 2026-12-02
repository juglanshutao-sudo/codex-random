"""Independent Cartesian strip integration. Stellar radius and centre are 1 and (0,0)."""
from math import asin, cos, fsum, pi, sin, sqrt


def strip_reference(z, k, u, n=32768):
    """Midpoint quadrature in transformed x, with an analytic integral along y."""
    left, right = max(-1., z-k), min(1., z+k)
    if left >= right:
        return 0.
    cuts = [left, right]
    if z > 0:
        switch = (1. + (z-k)*(z+k))/(2*z)
        if left < switch < right:
            cuts.insert(1, switch)

    def strips(a, b):
        for j in range(n):
            t = pi*(j+.5)/n
            x = a+(b-a)*sin(t/2)**2
            dx = (b-a)*.5*sin(t)*pi/n
            s = sqrt(max(0., (1.-x)*(1.+x)))
            p = sqrt(max(0., (k-(x-z))*(k+(x-z))))
            h = min(s, p)
            if s > 0:
                curved = h*sqrt(max(0., (s-h)*(s+h))) + s*s*asin(min(1., h/s))
                yield (2*(1-u)*h + u*curved)*dx
    return fsum(fsum(strips(a, b)) for a,b in zip(cuts, cuts[1:]))/(pi*(1-u/3))


if __name__ == '__main__':
    print('b,k,u,depth,depth_ppm')
    for b, k, u in [(0., .08, .6), (.97, .08, .6), (.97, .08, 0.)]:
        d = strip_reference(b,k,u)
        print(f'{b},{k},{u},{d:.12f},{d*1e6:.6f}')

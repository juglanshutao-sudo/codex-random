"""Independent grid likelihood and quadrature, before building the CLI."""
from math import erf, exp, log, pi, sqrt

w, length = 100.0, 80.0
for s in (10, 50, 130, 1e6):
    mu = s * sqrt(pi/2) * erf(w / (sqrt(2)*s))
    step = w / 5000
    numeric = step * sum(exp(-0.5*((k+0.5)*step/s)**2) for k in range(5000))
    print(f"sigma={s:g} m, erf_width={mu:.10f}, midpoint_error={numeric-mu:.3g} m")
    assert abs(mu-numeric)/mu < 1e-6

def score(y, t):
    frac = sqrt(pi/t)/2 * erf(sqrt(t)) if t else 1.0
    return -t * sum((v/w)**2 for v in y) - len(y)*log(frac)

grid = [0] + [10**(k/100) for k in range(-800, 1101)]
for ys in ((80,90), (1,), (0.01,), (10,20,30,40,50)):
    t = max(grid, key=lambda z: score(ys,z))
    sigma = w/sqrt(2*t) if t else float('inf')
    print(f"distances={ys}, grid_sigma={sigma:.6g} m")
    assert (t == 0) == (ys == (80,90))

for density, g0 in ((30,0.65),(19.5,1.0)):
    mu = 50 * sqrt(pi/2)*erf(sqrt(2))
    intensity_scale = 2*length*density*g0/1000
    ll = -intensity_scale*mu + sum(log(intensity_scale) - 0.5*(y/50)**2 for y in (3,28,71))
    print(f"D={density}, g0={g0}, example log point-process likelihood={ll:.12f}")

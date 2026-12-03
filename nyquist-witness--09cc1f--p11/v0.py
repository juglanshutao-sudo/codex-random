"""Minimal V0: measured winding changes across a narrow cubic crossing."""
import cmath
import math
import numpy as np

a, w, zeta = 0.7, 2.15, 0.002
d = np.polymul([1, a], [1, 2*zeta*w, w*w])
kcrit = d[1]*d[2]-d[3]
for gain in (0.99*kcrit, 1.01*kcrit):
    roots = np.roots(d + [0, 0, 0, gain])
    for n in (24, 12000, 120000):
        s = [0j, *(1j*np.geomspace(0.005, 100, n)),
             *(100*np.exp(1j*np.linspace(math.pi/2, 0, 13)[1:]))]
        s += [p.conjugate() for p in s[-2::-1]]
        f = 1 + gain/np.polyval(d, s)
        winding = round(sum(cmath.phase(y/x) for x,y in zip(f, f[1:]))/(2*math.pi))
        print(f'K/Kcrit={gain/kcrit:.2f} positive_freq={n} W={winding} Z_hat={-winding} Z_roots={sum(r.real>0 for r in roots)}')

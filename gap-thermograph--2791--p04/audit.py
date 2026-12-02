"""Optional independent oracle, run with SciPy installed."""
import itertools
import math
import platform
import scipy
from scipy.interpolate import PchipInterpolator
import thermograph as th

print(f"Python {platform.python_version()}, SciPy {scipy.__version__}")
max_error = 0.
count = 0
for name,tau,step in itertools.product(th.SCENARIOS,[4,8,16],[1,2,4]):
    tr = th.wave(name,tau)
    for lo,width in itertools.product([12,20,28,36,48,60,72],[8,16,32,48]):
        hi = lo+width
        xs = [t for t in range(0,121,step) if not lo<t<hi]
        ys = [tr.at(t) for t in xs]
        pchip = PchipInterpolator(xs,ys,extrapolate=False)
        roots = pchip.solve(8,extrapolate=False)
        edges = sorted({lo,hi,*[x for x in roots if math.isfinite(x) and lo<x<hi]})
        expected = sum(r-l for l,r in zip(edges,edges[1:]) if pchip((l+r)/2)>8)
        actual = th.estimate(list(zip(xs,ys)),"pchip",8,lo,hi)
        max_error = max(max_error,abs(actual-expected))
        count += 1
print(f"Compared {count} windows. Maximum absolute gap against SciPy roots: {max_error:.5g} min")
assert max_error < 1e-6

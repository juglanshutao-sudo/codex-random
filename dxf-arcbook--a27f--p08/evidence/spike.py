"""V0 experiment: compare direct sagitta-area subtraction against an 80-digit oracle."""
import math
import mpmath as mp

mp.mp.dps = 80
for raw in ("1e-12", "-1e-9", "1e-4", "-0.01", "1", "2.414213562373095"):
    b = float(raw)
    t = 4 * math.atan(b)
    r = (abs(b) + 1 / abs(b)) / 4
    direct = r*r*(t-math.sin(t))/2
    stable = b*(1/3+b*b*(1/15+b*b*(-1/105+b*b/315))) if abs(b) <= 0.01 else direct
    x = mp.mpf(raw)
    theta = 4*mp.atan(x)
    oracle = ((1+x*x)/(4*x))**2*(theta-mp.sin(theta))/2
    relative = float(abs(stable-oracle)/abs(oracle))
    print(f"bulge={raw:>18}   direct={direct:.14g}  stable={stable:.14g}  ref={float(oracle):.14g}  relerr={relative:.2g}")
    assert relative < 3e-15

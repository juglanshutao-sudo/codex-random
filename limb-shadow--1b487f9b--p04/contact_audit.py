"""85-digit independent Cartesian reference for the external-contact cases (mpmath)."""
import csv
import math
import sys

import mpmath as mp

from transit import measure

mp.mp.dps = 85


def cartesian_depth(k,z,u):
    k,z,u = map(mp.mpf,(k,z,u))
    width = 1+k-z
    if width <= 0:
        return mp.mpf(0)
    # x traverses the actual lens. Normalizing the integration interval and column
    # heights allows the adaptive rule to resolve even the very smallest lens.
    x0 = z-k
    switch = (1+z*z-k*k)/(2*z)
    yscale = mp.sqrt(width)

    def column(t):
        x = x0+width*t
        s = mp.sqrt(max(0,(1-x)*(1+x)))
        h = min(s,mp.sqrt(max(0,(k+x-z)*(k-x+z))))
        if not s:
            return 0
        curved = h*mp.sqrt(max(0,s*s-h*h))+s*s*mp.asin(min(1,h/s))
        return (2*(1-u)*h+u*curved)/yscale

    integral = mp.quad(column,[0,(switch-x0)/width,1])
    return width*yscale*integral/(mp.pi*(1-u/3))


def audit():
    z = math.nextafter(1.,math.inf)
    distance = z-1.
    cases = [(.16,1.16),(3e-16,z),(2e-16,z),(distance,z),
             (math.nextafter(distance,0.),z),(math.nextafter(distance,math.inf),z),
             (.08,1.08),(.125,1.125),(.16,1.159),(.08,1.079999999)]
    for k,b in cases:
        for u in (0.,.3,.6,.9,1.):
            pred = measure(k,b,u,64)
            ref = cartesian_depth(k,b,u)
            relative = abs(mp.mpf(pred['depth'])/ref-1) if ref else None
            if ref:
                width=mp.mpf(1)+mp.mpf(k)-mp.mpf(b)
                mu_max=mp.sqrt(width*(2-width))
                lo=(1-mp.mpf(u))/(1-mp.mpf(u)/3)
                hi=(1-mp.mpf(u)+u*mu_max)/(1-mp.mpf(u)/3)
                ratio=pred['depth']/pred['uniform_depth']
                bounds_ok=float(lo)-2e-15 <= ratio <= float(hi)+2e-15
            else:
                lo=hi=ratio=None
                bounds_ok=pred['depth']==0.
            yield dict(k=k,b=b,u=u,geometry=pred['geometry'],status=pred['inference_status'],
                       depth=pred['depth'],reference=mp.nstr(ref,18),
                       relative_error=mp.nstr(relative,5) if relative is not None else None,
                       min_depth_ratio=float(lo) if lo is not None else None,
                       depth_ratio=ratio,max_depth_ratio=float(hi) if hi is not None else None,
                       bounds_ok=bounds_ok)


if __name__=='__main__':
    rows=list(audit())
    writer=csv.DictWriter(sys.stdout,fieldnames=rows[0])
    writer.writeheader()
    writer.writerows(rows)
    assert all(row['bounds_ok'] for row in rows)
    assert max(float(row['relative_error']) for row in rows if row['relative_error'])<2e-6

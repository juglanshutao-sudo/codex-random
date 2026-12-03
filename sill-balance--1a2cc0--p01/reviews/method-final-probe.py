from math import cos, pi, sqrt
from scipy.integrate import quad
import numpy as np
from scatter import exact_discharge, compare_waves
h=.65; t=.47; amp=.00002; c1=sqrt(9.81); c2=sqrt(9.81*(1-h))
# Integrate interface discharge delivered in retarded time over each downstream cell.
def q(x):
    emission=t-(x-5)/c2
    distance=5-c1*emission-3.5
    return amp*c1*c2/(c1+c2)*cos(pi*distance/(2*.85))**2 if emission>=0 and abs(distance)<.85 else 0.
edges=np.linspace(5,10,33)
expected=np.array([quad(q,a,b,epsabs=1e-16)[0]/(b-a) for a,b in zip(edges,edges[1:])])
print('new_case', 'height/t/amplitude',h,t,amp,'analytic_peak',max(expected),'max_abs_quad_delta',max(abs(expected-exact_discharge(h,amp,t,64)[32:])))
for n in (128,1024):
    rows,_=compare_waves(h,amp,t,n)
    for r in rows:
        if r['region']=='downstream':print('profile',n,r['method'],r['relative_profile_error'])
for t in (0,.1):
    rows,_=compare_waves(h,amp,t,128)
    print('before_arrival',t,[(r['exact_peak'],r['relative_profile_error']) for r in rows if r['region']=='downstream'])

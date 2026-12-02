import csv, math, pathlib, sys
import numpy as np
from scipy.special import ellipe
d=pathlib.Path(sys.argv[1])
with (d/'raw.csv').open() as f: rows=list(csv.DictReader(f))
max_delta=0.; cases=viol=0; worst=0.
for i in range(0,len(rows),3):
    r=rows[i];a,b,h,angle,px,py=(float(r[k]) for k in ('width','height','pitch','angle_deg','phase_x','phase_y'))
    a/=2;b/=2
    radius=math.ceil((a+b)/h)+3
    coords=np.arange(-radius,radius+1)
    x,y=np.meshgrid((coords-px)*h,(coords-py)*h)
    theta=math.radians(angle if r['kind']!='circle' else 0)
    u=x*math.cos(theta)+y*math.sin(theta);v=-x*math.sin(theta)+y*math.cos(theta)
    tol=8*math.ulp(1.)
    if r['kind']=='rectangle': mask=(abs(u)<=a*(1+tol))&(abs(v)<=b*(1+tol));truth=4*(a+b)
    else: mask=np.hypot(u/a,v/b)<=1+tol;A,B=sorted((a,b),reverse=True);truth=4*A*ellipe(1-(B/A)**2)
    counts=[np.count_nonzero(mask[:,1:] ^ mask[:,:-1]),np.count_nonzero(mask[1:,:] ^ mask[:-1,:]),
            np.count_nonzero(mask[1:,1:] ^ mask[:-1,:-1]),np.count_nonzero(mask[1:,:-1] ^ mask[:-1,1:])]
    assert list(map(int,(r[k] for k in ('cross_h','cross_v','cross_dplus','cross_dminus'))))==counts
    assert mask.sum()==int(r['pixels'])
    delta=abs(float(r['truth'])-truth);max_delta=max(max_delta,delta);assert delta<=float(r['quad_bound'])+2e-13
    H,V,A,B=counts
    estimates=[h*(H+V),math.pi/4*h*(H+V),math.pi*h/8*(H+V+(A+B)/math.sqrt(2))]
    for expected, rec in zip(estimates,rows[i:i+3]): assert abs(expected-float(rec['estimate']))<1e-12
    e2,e4=[abs(x/truth-1) for x in estimates[1:]];viol+=int(e4>=e2);worst=max(worst,100*(e4-e2));cases+=1
print(cases,'masks, independent counts and three lengths pass;',viol,'H2 violations, largest reversal gap pp',worst,'max truth discrepancy',max_delta)

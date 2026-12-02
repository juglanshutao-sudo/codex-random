"""Review-only check coupling published equation (34) to fresh study rows, no solver imports."""
import csv, sys
from statistics import median
from math import isclose
import mpmath as m
m.mp.dps=100
def exact(f):
    a,b=f.as_integer_ratio()
    return m.mpf(a)/b
rows=list(csv.DictReader(open(sys.argv[1])))
main=[r for r in rows if r['group']=='grid']
counts={k:median(int(r['evaluations']) for r in main if r['method']==k) for k in ('cubic','mean','bisect')}
checked,hits,worst=0,0,0
for row in main:
    if row['method']!='loose':continue
    e,M=(exact(float.fromhex(row[name])) for name in ['e_hex','M_hex'])
    # Separate arbitrary precision Newton solving from Taylor/cubic scale.
    root=m.findroot(lambda E:E-e*m.sin(E)-M,(6*M/e)**(m.mpf(1)/3),df=lambda E:1-e*m.cos(E))
    angle=lambda E:2*m.atan(m.sqrt((1+e)/(1-e))*m.tan(E/2))
    returned=exact(float(row['E']))
    error=float(abs(angle(root)-angle(returned)))
    # Reported direction includes double coordinate transform; compare with absolute tolerance.
    assert isclose(error,float(row['angle_error']),rel_tol=1e-13,abs_tol=2e-15)
    residual=abs(returned-e*m.sin(returned)-M)
    hits += residual <= m.mpf('1e-14') and error > 1e-6
    checked+=1
    worst=max(worst,error)
print('paired median evaluations',counts,'checked',checked,'residual/angle witnesses',hits,'worst angle',worst)

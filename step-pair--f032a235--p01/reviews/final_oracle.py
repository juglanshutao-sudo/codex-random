"""80-digit power-by-squaring, independently of Floquet/Gram/time-study code."""
import csv
from decimal import Decimal as D, getcontext
from fractions import Fraction
from functools import cache
from math import cos, sin
from pathlib import Path
import sys
getcontext().prec = 80
getcontext().Emax=9999999
getcontext().Emin=-9999999
I=(D(1),D(0),D(0),D(1))

def mul(x,y):
    a,b,c,d=x; e,f,g,h=y
    return a*e+b*g,a*f+b*h,c*e+d*g,c*f+d*h

@cache
def step(token):
    q=Fraction(token)
    s=D(q.numerator)/D(q.denominator)
    kick=(D(1),D(0),-s/2,D(1))
    drift=(D(1),s,D(0),D(1))
    return mul(kick,mul(drift,kick))

@cache
def power(u,w,n):
    if n==0: return I
    if n==1: return mul(step(w),step(u))
    half=power(u,w,n//2)
    sq=mul(half,half)
    return mul(sq,power(u,w,1)) if n%2 else sq

def squared_largest(m):
    a,b,c,d=m
    left=a*a+c*c
    right=b*b+d*d
    return (left+right+((left-right)**2+4*(a*b+c*d)**2).sqrt())/2

root=Path(sys.argv[1])
for name in ('gain_grid','gain_edges','gain_angles'):
    max_closed=max_observed=0.
    nrows=0
    with (root/(name+'.csv')).open() as f:
        for row in csv.DictReader(f):
            mat=power(row['u'],row['w'],int(row['n']))
            ref=float(squared_largest(mat).ln())
            max_closed=max(max_closed,abs(ref-float(row['log_gain_closed'])))
            max_observed=max(max_observed,abs(ref-float(row['log_gain_gram'])))
            if name=='gain_angles':
                angle=float(row['angle_rad'])
                x,y=D(cos(angle)),D(sin(angle))
                a,b,c,d=mat
                direction=float((((a*x+b*y)**2+(c*x+d*y)**2)/(x*x+y*y)).ln())
                assert abs(direction-ref)<2e-11
            nrows+=1
    print(name,'samples',nrows,'max closed error vs Decimal',max_closed,'max observed error vs Decimal',max_observed)
    assert max(max_closed,max_observed) <= (2e-6 if name=='gain_edges' else 2e-8)
print('u=w=1 cycle 999999, high precision log gain',squared_largest(power('1','1',999999)).ln())
print('unstable million cycles, high precision log gain',squared_largest(power('4/5','19/10',1000000)).ln())

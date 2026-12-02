"""Bare reservoir probe before composing the full score. Python standard library."""
import csv
from math import sqrt
import sys

def pressure(t, p, count, dt):
    return p+dt*(1.6*(1-p)-.19*count*sqrt(p))

writer=csv.writer(sys.stdout,lineterminator="\n")
writer.writerow(["second","open_pipes","relative_pressure"])
p=1
low=1
for n in range(601):
    t=n/100
    count=1+3*(2<=t<4)
    if n%25==0:
        writer.writerow([t,count,round(p,6)])
    if 2<=t<=4:
        low=min(low,p)
    p=pressure(t,p,count,.01)
assert low<.65 and .86<p<.92

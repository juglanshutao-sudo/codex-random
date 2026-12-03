from math import pi, isclose
from engine import annulus, fill_bounds, predicted, pack

assert isclose(predicted((1,1), (10,10), (.2,.2), 2)[0], 120*pi)
samples = [dict(release=[d,d], length=[n,n]) for d,n in
           [(10,48*pi), (8,37.5*pi)]]
f = fill_bounds(samples,(.2,.2),2)
assert all(isclose(a,b) for a,b in zip(f,(.4,.5)))
print("Analytic specimen: 120π tight; loose fill =",f)
print("Independent target D=10:", predicted(f,(10,10),(.2,.2),2))
stock=[("s1",10),("s2",10)]
def items(sizes):
    return [(str(i),n) for i,n in enumerate(sizes)]
a=pack(items([6,5,3,2,2,2]),stock)
assert a["status"]=="packed" and all(r["remaining"]==0 for r in a["stocks"])
print("Exact-fit, manual oracle:", a)
b=pack(items([6,6,6]),stock)
assert b["reason"]=="slots" and b["count"]==3 and b["slots"]==2
print("Fragmentation witness:",b)

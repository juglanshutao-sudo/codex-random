"""V0 standalone probe: a closed endpoint jump and a zero-coverage plateau."""
from math import nextafter
from statistics import NormalDist

z = NormalDist().inv_cdf(.975)
cut = 1/(1+z*z)
for name, ranges, points in [
    ("Wald", [(0.,0.),(1.,1.)], [0.,.25,1.]),
    ("Wilson", [(0.,1-cut),(cut,1.)], [nextafter(cut,0.),cut,.5]),
]:
    for p in points:
        members = [x for x,(lo,hi) in enumerate(ranges) if lo<=p<=hi]
        coverage = sum([1-p,p][x] for x in members)
        print(name, "n=1", f"p={p:.17g}", members, f"C={coverage:.17g}")

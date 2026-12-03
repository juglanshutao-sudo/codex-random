"""Independent reanalysis by /root/research_replication_final. Run from project root."""
import argparse
import csv
from decimal import Decimal, localcontext
import hashlib
import math
from pathlib import Path
import sys

from scipy.optimize import brentq

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from thermo import Hull
from path_scan import path

args = argparse.ArgumentParser()
for name in ("main","extra","v1"):
    args.add_argument(name, type=Path)
a = args.parse_args()

for replay, store in [(a.main, Path("evidence/v3/current")), (a.v1,Path("demo"))]:
    for name in ("boundaries.csv","queries.csv","grid.csv","config.json","phase-map.png"):
        data = (replay/name).read_bytes()
        match = data == (store/name).read_bytes()
        print("artifact",str(store/name),match,hashlib.sha256(data).hexdigest()[:16])
        assert match
assert a.extra.read_bytes() == Path("evidence/v3/path.csv").read_bytes()
with (a.main/"boundaries.csv").open() as f:
    rows = list(csv.DictReader(f))
assert len(rows) == 18
for row in rows:
    c = float(row["chi"])
    if c <= 2:
        assert row["grid_status"] == "single"
        continue
    def slope(x):
        return math.log(x)-math.log1p(-x)+c*(1-2*x)
    # Keep the center root outside the bracketing interval.
    s = .5-.5*math.sqrt(1-2/c)
    b = brentq(slope, 1e-45,s,xtol=1e-15)
    miss = 2*(s-b)/(1-2*b)
    assert abs(b-float(row["binodal_left"])) < 1e-13
    assert abs(miss-float(row["missed_fraction"])) < 1e-12
    if int(row["nodes"]) == 51:
        print("independent continuous root and missed fraction",c,b,miss)

def D(t):
    return Decimal.from_float(float(t))
with localcontext() as ctx:
    ctx.prec = 85
    def energy(x,c):
        if x in (0,1):
            return Decimal(0)
        return x*x.ln()+(1-x)*(1-x).ln()+c*x*(1-x)
    for chi,n,x,expected in [(2.0000001,10001,.4998,"resolved"),
                             (4*math.log(2),3,0.,"unresolved_tie"),
                             (4*math.log(2)+1e-14,3,0.,"resolved"),
                             (4*math.log(2)-1e-14,3,0.,"unresolved")]:
        # The two symmetric grid endpoints form a feasible 50:50 lever mixture.
        gain = energy(D(.5),D(chi))-energy(D(x),D(chi))
        hull = Hull(chi,n)
        status = hull.summary()["grid_status"]
        grid = hull.bulk(.5)["grid"]
        print("resolution: chi/n/constituent/decimal gain/status/returned gain",chi,n,x,float(gain),status,grid["gain"])
        assert status == expected
        if expected == "resolved":
            assert gain > 0 and grid["phases"] == 2 and grid["gain"] > 0
            assert abs(float(gain)-grid["gain"]) < max(3e-17,abs(float(gain))*1e-6)
    chi = 2.5
    # Bisection for the nontrivial endpoint using the independently written derivative.
    lo,hi = D(.1),D(.2)
    for _ in range(290):
        r = (lo+hi)/2
        derivative = r.ln()-(1-r).ln()+D(chi)*(1-2*r)
        if derivative > 0: hi = r
        else: lo = r
    ref = (lo+hi)/2
    for x in (math.nextafter(float(ref),0), math.nextafter(float(ref),1)):
        true_gain = energy(D(x),D(chi)) - energy(ref,D(chi)) if D(x)>ref else Decimal(0)
        result = Hull(chi,31).bulk(x)["continuous"]
        print("1-ulp binodal neighbour",x,float(true_gain),result["phases"],result["gain"])
        assert math.isclose(result["gain"], float(true_gain), rel_tol=1e-12)
    # Adjacent representable compositions on each side of the critical point.
    for x in [math.nextafter(.5,0), math.nextafter(.5,1),.49999999,.2,.8]:
        expected = float(1/(2*D(x)*(1-D(x))))
        actual = next(path(x,1.9,2.1,2,7))["local_instability"]
        print("spinodal threshold",x,expected,actual)
        assert abs(expected-actual) <= math.ulp(expected)
with a.extra.open() as f:
    rows = list(csv.DictReader(f))
two = [r for r in rows if r["phases"] == "2"]
for r in two:
    x1,x2,frac = (float(r[k]) for k in ("composition_a","composition_b","fraction_b"))
    assert abs((1-frac)*x1+frac*x2-.2) < 1e-12
print("additional path",len(rows),"two-phase rows",len(two),"max mass residual",max(float(r["mass_residual"]) for r in rows))


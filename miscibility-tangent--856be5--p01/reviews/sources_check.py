"""Independent source review. Run with the project directory as the working directory."""
import csv
import io
import json
import math
import subprocess
import sys
import tempfile
from decimal import Decimal as D, localcontext
from pathlib import Path

def run(*args):
    return subprocess.check_output([sys.executable, *args], text=True)

def energy(x, chi):
    def part(z):
        return z*math.log(z) if z else 0.0
    return part(x) + part(1-x) + chi*x*(1-x)

def coexist(chi):
    lo, hi = 0., (1-math.sqrt(1-2/chi))/2
    for _ in range(80):
        x=(lo+hi)/2
        if math.log(x)-math.log1p(-x)+chi*(1-2*x)<0:
            lo=x
        else:
            hi=x
    return (lo+hi)/2

with tempfile.TemporaryDirectory() as temp:
    run('phase.py','study','--out',temp)
    rows=list(csv.DictReader((Path(temp)/'boundaries.csv').open()))
errors={n:[] for n in [51,201,801]}
fractions={}
for row in rows:
    chi=float(row['chi'])
    n=int(row['nodes'])
    if chi<=2:
        assert row['grid_status']=='single' and not row['missed_fraction']
        continue
    b=coexist(chi)
    spin=(1-math.sqrt(1-2/chi))/2
    fractions[chi]=2*(spin-b)/(1-2*b)
    assert math.isclose(fractions[chi],float(row['missed_fraction']),abs_tol=5e-13)
    g=min((i/(n-1) for i in range(n//2+1)),key=lambda x:energy(x,chi))
    errors[n].append(abs(g-b))
    assert abs(g-float(row['grid_left']))<1e-14
print('negative controls=1.8,2; measured missed fraction',fractions)
print('worst endpoint errors',{n:max(v) for n,v in errors.items()})
assert max(errors[801])<max(errors[51])
for chi,n,x in [(2.01,9,.5),(2.0001,51,.5),(2.5,51,.2),(2.5,51,.14479410825606473)]:
    q=json.loads(run('phase.py','query','--chi',str(chi),'--nodes',str(n),'--bulk',str(x)))
    print('query',chi,n,x,q['boundaries']['grid_status'],q['continuous']['phases'],q['continuous']['gain'])
if Path('path_scan.py').exists():
    with localcontext() as context:
        context.prec=100
        for x in [.2,.8,.5,.49999999999999983,.5000000000000003,.25,.75,1e-250,math.nextafter(1,0)]:
            z=D.from_float(x)
            oracle=float(((1-z)/z).ln()/(1-2*z)) if z!=D('.5') else 2.
            lines=run('path_scan.py','--bulk',str(x),'--start','1.9','--stop','2.8','--steps','4')
            row=next(csv.DictReader(io.StringIO(lines)))
            actual=float(row['coexistence_onset'])
            print('path input/oracle/export',repr(x),repr(oracle),repr(actual))
            assert abs(actual-oracle)<=4*math.ulp(oracle)
            spin_ref=float(1/(2*z*(1-z)))
            spin=float(row['local_instability'])
            assert abs(spin-spin_ref)<=2*math.ulp(spin_ref)
            print('spinodal oracle/export',repr(spin_ref),repr(spin))

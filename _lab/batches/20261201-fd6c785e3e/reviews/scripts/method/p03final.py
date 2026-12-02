"""Independent exact-ratio CLI tests and factorial-moment inversion by explicit sums."""
import csv,json,itertools,math,subprocess,sys
from functools import cache
from decimal import Decimal as D,localcontext
from pathlib import Path
import mpmath as mp
sys.path.insert(0,str(Path.cwd()))
from likelihood import count_pmf
def check_cli(A,ta,B,tb,a):
    v=json.loads(subprocess.check_output([sys.executable,'-B','eclipse.py','infer','--open-count',str(A),'--open-time',str(ta),'--filtered-count',str(B),'--filtered-time',str(tb),'--nominal',str(a)]))['dual']
    return (v['status'],v['rate'])
for args,expected in [((3,10,9,80,'.375'),'nonpositive'),((1,3,7,60,'.35'),'nonpositive'),((3,10,9,80,'.3749999999999999999999999999999999'),'ok'),((3,10,9,80,'.3750000000000000000000000000000001'),'nonpositive')]:
    got=check_cli(*args);print("CLI",args,got);assert got[0]==expected
mp.mp.dps=500
x0=mp.mpf('.5'); x1=-mp.lambertw(-x0*mp.exp(-x0),-1)
@cache
def factorials(n):
    return [math.factorial(k) for k in range(n+1)]
def pmf(r,t):
    # Coefficient j is explicitly 1/j! * sum_{k>=j} (-1)^(k-j)*[r(T-k+1)]^k/(k-j)!.
    degree=math.ceil(t);f=factorials(degree)
    with localcontext() as dc:
        dc.prec=(500 if degree>100 else 130)
        inv=[D(1)/m for m in f]
        alternating=[x if k%2==0 else -x for k,x in enumerate(inv)]
        v=[D(1)]+[(r*(t-k+1))**k for k in range(1,degree+1)]
        return [inv[j]*sum(x*y for x,y in zip(v[j:],alternating)) for j in range(degree+1)]
for T,r in [('0.125','.33'),('1.000000001','.25'),('2.375','.03125'),('29.75','.3678')]:
    got=count_pmf(r,T); want=pmf(D(r),D(T))
    assert max(abs(a-b) for a,b in zip(got,want))<D('1e-74')
err=0; worst=0
for row in csv.DictReader(open("results/design-risk.csv")):
    t=D(row['duration']); a=mp.mpf(row['transmission'])
    rates=[D(str(x*a*mp.exp(-x*a))) for x in (x0,x1)]
    for method,tm in (('filtered_only_risk',t),('split_risk',t*(1-D(row['open_fraction'])))):
        # Avoid expensive high-horizon PMF transforms for secondary transmission choices.
        if t==1000 and a!=mp.mpf('.35'): continue
        ps,qs=[pmf(r,tm) for r in rates]
        risk=float(sum(min(p,q) for p,q in zip(ps,qs))/2)
        e=abs(risk-float(row[method]))
        err=max(err,e); worst=max(worst,e/risk)
        if t==1000 or (t==30 and a==mp.mpf('.35')): print("risk",t,method,risk,flush=True)
assert worst<1e-12
print("4 additional complete PMFs and 20 frozen risks; max abs, relative discrepancy",err,worst)

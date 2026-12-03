import csv, json, math, subprocess, sys
from fractions import Fraction as F
from pathlib import Path
def parse(s):
    if '0x' not in s:return F(s)
    a,b=s.split('/');return F(int(a,16),int(b,16))
def rounded(x,d):
    if not x:return F(0)
    ax=abs(x); digits=len(str(ax.numerator))-len(str(ax.denominator))
    if ax< F(10)**digits:digits-=1
    quantum=F(10)**(digits-d+1); n=round(ax/quantum)
    return n*quantum if x>0 else -n*quantum
for root in ('1/3','2/7'):
    t=F(1,2**1074);a=F(root);n=20
    rr=subprocess.run([sys.executable,'ledger.py','point','--root',root,'--degree','20','--t-hex',float(t).hex()],capture_output=True,text=True,check=True)
    doc=json.loads(rr.stdout)
    coeff=[F(float((-a)**(n-i)*(1-a)**i)) for i in range(n+1)]
    q=sum(v*math.comb(n,i)*t**i*(1-t)**(n-i) for i,v in enumerate(coeff));p=(t-a)**n
    for key in ('direct','casteljau'):
        d=doc[key]; assert parse(d['q'])==q and parse(d['p'])==p
        assert parse(d['storage'])+parse(d['evaluation'])==parse(d['total'])
    print('smallest subnormal independently recovered',root,'methods',2,'bytes',len(rr.stdout))
rows=list(csv.DictReader(open('evidence/v3/precision.csv')));checked=0
for r in rows[::19]:
    a=F(r['root']);n=int(r['degree']); t=F(float.fromhex(r['t_hex'])); digits=int(r['digits'])
    b=[F(float((-a)**(n-i)*(1-a)**i)) for i in range(n+1)]
    s=rounded(1-t,digits)
    while len(b)>1:
        b=[rounded(rounded(s*l,digits)+rounded(t*h,digits),digits) for l,h in zip(b,b[1:])]
    assert b[0]==F(r['y_decimal']),(r,b[0]);checked+=1
print('Integer quotient nearest-even rounding oracle: sampled decimal recursion rows',checked)

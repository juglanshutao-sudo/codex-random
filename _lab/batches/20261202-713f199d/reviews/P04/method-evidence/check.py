"""Run from P04 root. Positive-exponent high-precision reference on exact binary ratios."""
import csv
from collections import defaultdict

from mpmath import mp

mp.dps=150
def unpack(x):
    num,den=x.as_integer_ratio()
    return mp.mpf(num)/den
rows=list(csv.DictReader(open('evidence/sweep.csv')))
worst=defaultdict(tuple)
dref=mp.mpf(0)
for r in rows:
    n=unpack(float(r['ntu'])); c=unpack(float.fromhex(r['cr_hex']))
    if c==1:
        truth=n/(1+n)
    else:
        g=mp.expm1(n*(1-c))
        truth=g/(g+1-c)
    dref=max(dref,abs(truth-mp.mpf(r['reference'])))
    err=abs(unpack(float(r['epsilon']))-truth)
    for bucket in ('all',r['group']):
        key=(bucket,r['method'])
        obs=(err,r['ntu'],r['cr_hex'],r['epsilon'],r['energy_residual_W'])
        if not worst[key] or worst[key][0]<err:
            worst[key]=obs
print('rows',len(rows),'max reference absolute deviation',float(dref))
for k in [('primary','direct'),('primary','stable'),('all','direct')]:
    err,n,c,eps,res=worst[k]
    print(*k,'abs_error',float(err),'NTU',n,'Cr_hex',c,'epsilon',eps,'balance residual W',res)

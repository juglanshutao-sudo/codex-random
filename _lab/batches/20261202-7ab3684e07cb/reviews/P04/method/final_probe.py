"""Read exact huge quotients without adjusting Python's decimal conversion safety cap."""
import csv
import json
import math
import subprocess
import sys
from collections import Counter
from fractions import Fraction as F
from functools import lru_cache
from pathlib import Path
def parse(s):
    if '0x' not in s:return F(s)
    n,d=s.split('/');return F(int(n,16),int(d,16))
@lru_cache(None)
def basis(a,n):
    vals=[F(float((-a)**(n-i)*(1-a)**i)) for i in range(n+1)]
    coeff=[]
    for i in range(n+1):
        coeff.append(math.comb(n,i)*vals[0])
        vals=[y-x for x,y in zip(vals,vals[1:])]
    return coeff
@lru_cache(None)
def truth(a,n,t):
    v=F()
    for k in reversed(basis(a,n)):v=v*t+k
    return v
def sign(v):return (v>0)-(v<0)
print("Python decimal digit cap",sys.get_int_max_str_digits())
for a in [F(1,3),F(2,7)]:
    for x in [float.fromhex('0x0.0000000000001p-1022'),float.fromhex('0x0.0000000000002p-1022')]:
        t=F(x);p=(t-a)**20;q=truth(a,20,t)
        proc=subprocess.run([sys.executable,'-B','ledger.py','point','--root',str(a),'--degree','20','--t-hex',x.hex()],capture_output=True)
        assert proc.returncode==0
        for method,data in json.loads(proc.stdout).items():
            v={k:parse(data[k]) for k in ('p','q','y','storage','evaluation','total')}
            assert v['p']==p and v['q']==q and (v['q']-v['p'],v['y']-v['q'],v['y']-v['p'])==(v['storage'],v['evaluation'],v['total'])
        print(str(a),x.hex(),"Q denominator bits",q.denominator.bit_length(),"json bytes",len(proc.stdout))
classes=Counter()
for row in csv.DictReader(Path('review-run/points.csv').open()):classes[row['root'],row['degree'],row['method'],row['sign_path']]+=1
groups=list(csv.DictReader(Path('review-run/strata.csv').open()))
for row in groups:
    assert sum(int(v) for k,v in row.items() if k not in ['root','degree','method','requested_points'])==int(row['requested_points'])==19
    for k in ['all_agree','storage_changed','evaluation_changed','restored','both_changed']:
        assert int(row[k])==classes[row['root'],row['degree'],row['method'],k]
print("all",len(groups),"sign strata matched")
proc=subprocess.run([sys.executable,'-B','precision.py','--grid','examples/grid.json','--out','review-precision'],capture_output=True)
assert proc.returncode==0,proc.stderr
tally=Counter();truth_mismatch=Counter()
for r in csv.DictReader(Path('review-precision/precision.csv').open()):
    x=F(float.fromhex(r['t_hex']));a=F(r['root']);n=int(r['degree'])
    q=truth(a,n,x);p=(x-a)**n;y=F(r['y_decimal']);d=int(r['digits'])
    assert (sign(p),sign(q),sign(y))==tuple(int(r['sign_'+k]) for k in 'pqy')
    tally[d]+=sign(q)!=sign(y);truth_mismatch[d]+=sign(y)!=sign(p)
print('stored-sign discrepancies',sorted(tally.items()),'original-sign discrepancies',sorted(truth_mismatch.items()))

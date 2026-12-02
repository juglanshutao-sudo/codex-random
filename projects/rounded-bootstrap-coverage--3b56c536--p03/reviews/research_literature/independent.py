"""Run from the frozen P03 project directory; standalone continuous-population calculation."""
import csv
from fractions import Fraction
from math import comb, floor, ceil
from statistics import NormalDist
from pathlib import Path
from tempfile import TemporaryDirectory
import sys, subprocess
normal = NormalDist()
def tail(n,p,k): # P(Bin(n,p) < k)
    return sum(comb(n,j)*p**j*(1-p)**(n-j) for j in range(k))
def coverage(n,lo,hi,p_lt,p_le):
    return 1-tail(n,p_le,lo)-tail(n,1-p_lt,n+1-hi)
with open('evidence/main/summary.csv') as f:
    for r in csv.DictReader(f):
        if r['method'] != 'percentile':
            continue
        n=int(r['n']); w=Fraction(r['width']); a=Fraction(r['phase'])
        lo,hi={15:(4,12),51:(19,33)}[n]
        if not w:
            p_lt=p_le=0.5
        else:
            lower_i = ceil(-a)-1
            upper_i = floor(-a)
            p_lt = normal.cdf(float((lower_i+a+Fraction(1,2))*w))
            p_le = normal.cdf(float((upper_i+a+Fraction(1,2))*w))
        expected=coverage(n,lo,hi,p_lt,p_le)
        print('n',n,'width',w,'phase',a,'analytic',round(expected,7),'observed',r['latent_coverage'])
with TemporaryDirectory() as t:
    dst=Path(t)/'run'
    args=[sys.executable,'-B','study.py','--sizes','7','--widths','0','--location','.1','--scale','1e-20','--replicates','100','--seed','8','--out',str(dst)]
    sub=subprocess.run(args,capture_output=True,text=True)
    print('alternate CLI exit',sub.returncode)
    if sub.returncode:
        print(sub.stderr)
    else:
        r=next(x for x in csv.DictReader((dst/'summary.csv').open()) if x['method']=='sign')
        print('raw sign coverage',r['latent_coverage'],'collapse',r['collapse_rate'],'ideal normal sign coverage',1-2/128)

"""Run from the extracted Step Pair project using Python and its standard library."""
from fractions import Fraction as Q
from collections import Counter
from math import acosh, hypot, log
import csv
import io
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path.cwd()))
from model import floquet
from timepath import observe

def matrix(u):
    # Acting on row-major (x,p) and using composition of separate shears.
    K = ((Q(1),Q(0)),(-u/2,Q(1)))
    D = ((Q(1),u),(Q(0),Q(1)))
    return mul(K,mul(D,K))

def mul(left,right):
    return tuple(tuple(sum(left[i][k]*right[k][j] for k in range(2))
                       for j in range(2)) for i in range(2))

rng = random.Random(197021)
kinds = Counter()
largest = 0
for _ in range(250):
    u,w = [Q(rng.randrange(1,2000),1000) for j in range(2)]
    p = mul(matrix(w),matrix(u))
    c = (p[0][0]+p[1][1])/2
    cc,label,g,rho=floquet(u,w)
    assert cc==c and p[0][0]*p[1][1]-p[1][0]*p[0][1]==1
    assert label==('exponential' if abs(c)>1 else 'bounded' if abs(c)<1 else 'linear')
    n=7
    power=((Q(1),Q(0)),(Q(0),Q(1)))
    for _ in range(n):
        power=mul(p,power)
    exact=log(hypot(*(float(x) for r in power for x in r)))
    largest=max(largest,abs(exact-observe(float(u),float(w),[n])[n][0]))
    kinds[label]+=1
print("250 exact two-step matrices/7-cycle response:", dict(kinds), "max_log_norm_error", largest)

with tempfile.TemporaryDirectory() as tmp:
    dest=Path(tmp)/'w.csv'
    proc=subprocess.run([sys.executable,'-B','step_pair.py','--omega','1e90',
            '--h1','8e-91','--h2','1e-90','--x0','0','--v0','1e-300',
            '--cycles','1','--csv',str(dest)],capture_output=True,text=True)
    print("underflow sample return code",proc.returncode)
    if proc.returncode==0:
        with dest.open() as f:
            fs=list(csv.DictReader(f))
        print("all initial (x,p,scale,logE):",sorted({tuple(r[k] for k in
            ('x_scaled','p_scaled','log_scale','log_energy')) for r in fs if r['cycle']=='0'}))
    print("physical initial log E",2*log(1e-300)-log(2))

# Standalone replay: import the implementation adjacent to this archived review.
from pathlib import Path
import sys
PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT))
from pathlib import Path
from itertools import product
from random import Random
from gaugepack import encode,decode

def vu(x): return max(1,(x.bit_length()+6)//7)
def vz(x): return vu(2*x if x>=0 else -2*x-1)
def lengths(xs,b):
    common=5+vu(len(xs))
    if xs: common+=vz(xs[0])
    if len(xs)>1: common+=vz(xs[1]-xs[0])
    d=[v-u for u,v in zip(xs,xs[1:])]
    a=[vz(v) for v in d[1:]]
    c=[vz(v-u) for u,v in zip(d,d[1:])]
    return [common+sum(a), common+sum(c), common+vu(b)+sum(1+min(sum(a[i:i+b]),sum(c[i:i+b])) for i in range(0,len(a),b))]

modes=['delta','second','adaptive']
cases=[list(t) for n in range(5) for t in product([-2**31,-64,0,63,2**31-1],repeat=n)]
rng=Random(770177)
for n in [31,32,33,63,64,65,220]:
    cases.append([rng.randrange(-2**31,2**31) for _ in range(n)])
checks=0
for xs in cases:
    for b in [1,2,7,32,128,2**31-1]:
        for target, mode in zip(lengths(xs,b),modes):
            packed,_=encode(xs,mode,b)
            assert len(packed)==target and decode(packed)==xs
            checks+=1
tot_best=tot_ad=0
for source in sorted((PROJECT / 'evidence/results/primary').glob('*.txt')):
    xs=list(map(int,source.read_text().splitlines()))
    a,c,ad=lengths(xs,32)
    tot_best+=min(a,c)
    tot_ad+=ad
print("independent costs and reconstructions",checks)
print("archived primary independent totals", tot_best,tot_ad,(1-tot_ad/tot_best)*100)
for name,x in [('tiny constant',[42]*17),('alternating texture',[100,164,100,164]*1024)]:
    a,c,ad=lengths(x,32)
    print(name,min(a,c),ad,100*(1-ad/min(a,c)))

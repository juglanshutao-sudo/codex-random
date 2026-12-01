# Standalone replay: import the implementation adjacent to this archived review.
from pathlib import Path
import sys
PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT))
from fractions import Fraction as F
from random import Random
from math import isclose
from ledger import Case,analyze
rng=Random(94661)
n=0
worst=0
for trial in range(200):
    mesh=[0,*sorted(rng.sample(range(1,32),8)),32]
    layers=[0,*sorted(rng.sample(mesh[1:-1] if trial%2 else range(1,32),4)),32]
    k=[F(rng.randrange(1,51),rng.randrange(1,51)) for _ in range(5)]
    q=F(-32 if trial%3 else 32,1)/sum(F(b-a,1)/v for a,b,v in zip(layers,layers[1:],k))
    c=Case('oracle',[a/32 for a in mesh],[a/32 for a in layers],list(map(float,k)),
           [0,1] if trial%3 else [1,0])
    for law in (['segments','harmonic'] if c.aligned else ['segments']):
        result=analyze(c,law)
        err=abs(result.row['mean_flux']/float(q)-1)
        worst=max(err,worst)
        assert err<1e-9
        n+=1
print("exact rational independent oracle",n,"worst",worst)

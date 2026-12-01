# Standalone replay: import the implementation adjacent to this archived review.
from pathlib import Path
import sys
PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT))
from fractions import Fraction as F
from ledger import Case,analyze
import random
r=random.Random(2187)
mx=[0,0,0,0]
for i in range(150):
    cells=[F(0)]+[F(j,64) for j in sorted(r.sample(range(1,64),r.randint(1,12)))]+[F(1)]
    if i%2: layers=[F(0),*sorted(r.sample(cells[1:-1],r.randint(0,len(cells)-2))),F(1)]
    else: layers=[F(0),*[F(j,100) for j in sorted(r.sample(range(1,100),r.randint(1,4)))],F(1)]
    ks=[F(r.choice([1,2,7,19,101])) for _ in layers[1:]]
    left,right=r.sample(range(-10,10),2)
    case=Case(str(i),list(map(float,cells)),list(map(float,layers)),list(map(float,ks)),[left,right])
    R=sum((b-a)/k for a,b,k in zip(layers,layers[1:],ks))
    q=(left-right)/R
    for law in ['segments']+(['harmonic','arithmetic'] if i%2 else []):
        result=analyze(case,law)
        if law=='arithmetic':
            pe=result.row['predicted_excess']
            mx[3]=max(mx[3],abs(result.row['flux_ratio']-1-pe))
            continue
        mx[0]=max(mx[0],abs(result.row['mean_flux']/float(q)-1))
        for j,x in enumerate((a+b)/2 for a,b in zip(cells,cells[1:])):
            Rs=sum(max(0,min(x,b)-a)/k for a,b,k in zip(layers,layers[1:],ks))
            mx[1]=max(mx[1],abs(float(left-q*Rs)-result.temperatures[j])/abs(left-right))
        mx[2]=max(mx[2],result.row['flux_spread'])
print('150 exact-fraction oracle cases:',mx)
for scale in (1e-150,1e150):
    c=Case('scaled',[0,.5,1],[0,.5,1],[scale,2*scale],[1,0])
    for law in ('harmonic','arithmetic'):
        try: print(scale,law,analyze(c,law).row)
        except Exception as e: print(scale,law,type(e).__name__,str(e))

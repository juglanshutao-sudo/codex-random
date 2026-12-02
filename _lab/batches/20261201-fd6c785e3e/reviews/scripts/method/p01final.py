"""Exact reachable sign across mixtures, using all missing-cell completions."""
import io,itertools,sys,random
from pathlib import Path
from fractions import Fraction as F
sys.path.insert(0,str(Path.cwd()))
from mixture import target_mixture
from rates import Cell,Row
rng=random.Random(38709)
def sign_set(values):
    if min(values)>0: return 'positive'
    if max(values)<0: return 'negative'
    if min(values)==max(values)==0: return 'zero'
    return 'abstain'
nconn=point_checks=segment_checks=0
for case in range(400):
    n=rng.randint(1,4)
    w1=[rng.randint(0,6) for _ in range(n)]
    w2=[rng.randint(0,9) for _ in range(n)]
    if sum(w1)==0: w1[0]=1
    if sum(w2)==0: w2[-1]=1
    obs=[]
    for k in range(2*n):
        denom=rng.randint(0,3)
        obs.append(Cell(rng.randint(0,denom),denom))
    rows=[Row(str(j),F(w1[j]),obs[j],obs[j+n]) for j in range(n)]
    stream=io.StringIO("stratum,weight\n"+''.join(f"{j},{w2[j]}\n" for j in reversed(range(n))))
    got=target_mixture(rows,stream)
    missing=[j for j in range(2*n) if obs[j].rate is None]
    functions=[]
    for z in itertools.product((0,1),repeat=len(missing)):
        filled=[c.rate for c in obs]
        for i,q in zip(missing,z): filled[i]=F(q)
        delta=[a-b for a,b in zip(filled[:n],filled[n:])]
        functions.append(tuple(sum(F(w,sum(W))*d for w,d in zip(W,delta)) for W in (w1,w2)))
    expected={F(0),F(1)}
    for (a,b) in functions:
        if a==b: continue
        root=-a/(b-a)
        if 0<root<1:
            vals=[p+root*(q-p) for p,q in functions]
            if min(vals)==0 or max(vals)==0: expected.add(root)
    # If a bound is identically zero, roots of nonextremal completions add
    # no change and must not be included among the reported knots.
    expected={r for r in expected if r in (0,1) or
              any((lo[0]!=lo[1] and lo[0]+r*(lo[1]-lo[0])==0) for lo in
              [(min(x[0] for x in functions),min(x[1] for x in functions)),
               (max(x[0] for x in functions),max(x[1] for x in functions))])}
    assert list(sorted(expected))==got["breakpoints"]
    nconn+=len(expected)-2
    for i,z in enumerate(got["at_breakpoints"]):
        t=z["t"]; vals=[p+t*(q-p) for p,q in functions]
        assert (min(vals),max(vals),sign_set(vals))==(z["lower"],z["upper"],z["sign"])
        point_checks+=1
    for seg in got["open_segments"]:
        l,r=seg["left"],seg["right"]
        for mult in (F(1,10001),F(1,3),F(10000,10001)):
            t=l+(r-l)*mult
            vals=[p+t*(q-p) for p,q in functions]
            assert seg["sign"]==sign_set(vals);segment_checks+=1
print("400 tables; interior zero-crossings",nconn,"breakpoint checks",point_checks,"within-segment checks",segment_checks)

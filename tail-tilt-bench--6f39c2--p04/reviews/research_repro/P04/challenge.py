"""Independent rational generating function and second-moment convolution."""
from fractions import Fraction
from pathlib import Path
from decimal import Decimal
import json,gzip,sys
import mpmath as mp
from scipy.optimize import minimize_scalar
mp.mp.dps=90
def poly(pairs):
    z=[1]
    for left,right in pairs:
        z=[x+y for x,y in zip([left*v for v in z]+[0],[0]+[right*v for v in z])]
    return z
def tail(q,k):return sum(poly([(1-x,x) for x in q])[k:])
def rational_tail(xs,k):
    roots=list(map(Fraction,xs))
    coeff=poly([(x.denominator-x.numerator,x.numerator) for x in roots])
    den=1
    for x in roots:den*=x.denominator
    return Fraction(sum(coeff[k:]),den)
def as_mp(f): return mp.mpf(f.numerator)/f.denominator
def tilted(p,t):return [x*mp.exp(t)/(1+x*mp.expm1(t)) for x in p]
def second(p,q,k):return sum(poly([((1-x)**2/(1-y),x*x/y) for x,y in zip(p,q)])[k:])
def solve(p,k):
    if sum(p)<=k and abs(sum(p)-k)>mp.mpf('1e-80'):
        return bisect(p,k)
    return mp.mpf(0)
def bisect(p,k):
    l=mp.mpf(0); h=mp.mpf(2)
    while sum(tilted(p,h))<k:h*=2
    for _ in range(240):
        mid=(l+h)/2
        if sum(tilted(p,mid))<k:l=mid
        else:h=mid
    return (l+h)/2
base=Path(sys.argv[1])
spec=json.loads((base/'fixtures/suite.json').read_text(),parse_float=Decimal)
report=json.load(gzip.open(base/'evidence/suite.json.gz','rt'))
ref={(c['name'],c['threshold']):c for c in report['conditions']}
errs=[0,0,0]; checks=0; ratio=[]
for case in spec['cases']:
    p=[mp.mpf(str(x)) for x in case['probabilities']]
    for k in case['thresholds']:
        exact=as_mp(rational_tail(case['probabilities'],k)); t=solve(p,k)
        c=ref[case['name'],k]; rr={}
        for arm,scale in zip(['plain','half','matched','double'],[0,mp.mpf('.5'),1,2]):
            q=tilted(p,t*scale); m=second(p,q,k); var=m-exact**2; got=c['methods'][arm]
            expected=(exact,tail(q,k),var)
            observed=(c['exact_tail'],got['proposal_hit'],got['variance_single'])
            for i,(truth,obs) in enumerate(zip(expected,observed)):
                errs[i]=max(errs[i],abs(mp.mpf(obs)/truth-1))
            rr[arm]=var;checks+=1
        if mp.mpf('1e-8')<=exact<=mp.mpf('1e-3'):ratio.append(mp.sqrt(rr['matched']/rr['plain']))
print('validated arms',checks,'max relative errors for tail, hit, variance',*[mp.nstr(x,7) for x in errs], 'eligible ratios',len(ratio),mp.nstr(min(ratio),7),mp.nstr(max(ratio),7))
# Distinct independent proposal baseline for a previously unexamined model.
p=[mp.mpf(str(x)) for x in (.002,.012,.045,.075,.11,.18,.27,.36,.49,.67,.81,.91)]
k=9; t=solve(p,k); exact=tail(p,k)
opt=minimize_scalar(lambda z:float(mp.log(second(p,tilted(p,z),k))),bounds=(0,12),method='bounded')
matched=second(p,tilted(p,t),k)-exact**2; best=second(p,tilted(p,opt.x),k)-exact**2
print('off-grid exact tail',mp.nstr(exact,10),'matched theta',mp.nstr(t,9),'variance-optimal theta',opt.x,'RSE ratio optimal/matched',mp.nstr(mp.sqrt(best/matched),8))
# Independent OS-independent PCG64 seed, pathwise products and common uniforms.
import numpy as np
rng=np.random.default_rng(20261202)
u=rng.random((64,384,len(p)));pf=np.array(p,dtype=float);actual=float(exact)
for arm,scale in [('plain',0),('half',.5),('matched',1),('double',2)]:
    q=np.array(tilted(p,t*scale),dtype=float)
    bits=u<q
    indicator=bits.sum(axis=2)>=k
    ratio=np.prod(np.where(bits,pf/q,(1-pf)/(1-q)),axis=2)
    estimates=(indicator*ratio).mean(axis=1)
    print('holdout PCG64',arm,'zero_batches',sum(estimates==0),'of 64; relative bias',round(float(estimates.mean()/actual-1),5))

import math, itertools, csv, gzip, json, statistics
from collections import defaultdict
from scipy.optimize import minimize_scalar
from scipy.stats import poisson, binom
from scipy.optimize import brentq
from shelf import estimate
from intervals import rate_interval
rows=[(4,7),(6,6),(0,0),(5,8),(8,8),(2,7),(6,6)]
obj=lambda m: -sum(poisson.logpmf(s,m) if s<c else poisson.logsf(c-1,m) for s,c in rows)
r=minimize_scalar(obj,bounds=(0.00001,42),method='bounded', options={'xatol':1e-11}).x
loss=sum(sum((k-s)*poisson.pmf(k,r) for k in range(s,100))/poisson.sf(s-1,r) for s,c in rows if s==c)/7
print("Direct summed log-PMF/log-SF and explicit tail loss:",r,loss)
bounds=[range(s,13) if s==c else [s] for s,c in rows]
attain=[sum(d-s for d,(s,c) in zip(v,rows))/7 for v in itertools.product(*bounds)]
print("Feasible latent vectors / min-max loss",len(attain),min(attain),max(attain))
p_lo=brentq(lambda p:binom.sf(2,6,p)-.025,0,1)
p_hi=brentq(lambda p:binom.cdf(3,6,p)-.025,0,1)
print("Direct root interval",*(brentq(lambda l:poisson.sf(5,l)-p,.001,40) for p in [p_lo,p_hi]))
cover=[]
for t,n in itertools.product([1,3,7],[1,4,9,23]):
    ints=[rate_interval(t,k,n) for k in range(n+1)]
    for r in range(1,160):
        x=r/10;p=poisson.sf(t-1,x);cover.append(sum(binom.pmf(k,n,p) for k,d in enumerate(ints) if d['lower']<=x and (d['upper'] is None or d['upper']>=x)))
print("Coverage on fixed stock grids:",len(cover),min(cover))
groups=defaultdict(list)
with gzip.open('evidence/s1/days.csv.gz','rt') as f:
    for z in csv.DictReader(f):
        d,c,y=map(int,[z['demand'],z['stock'],z['sales']]);assert y==min(d,c)
        groups[z['case'],z['repeat']].append((d,c,y))
gain=defaultdict(list); maxerr=0.
for z in csv.DictReader(open('evidence/s1/replicates.csv')):
    obs=groups[z['case'],z['repeat']]; sale=statistics.mean(y for d,c,y in obs); lost=statistics.mean(d-y for d,c,y in obs)
    rate=float(z['poisson_rate']); expected_loss=rate-sale
    pair=(abs(8-sale)-abs(8-rate),lost-abs(lost-expected_loss)); gain[z['case']].append(pair)
    maxerr=max(maxerr,*(abs(i-float(z[k])) for k,i in zip(['rate_gain','loss_gain'],pair)))
print('Raw observations, runs, gain discrepancy',sum(map(len,groups.values())),len(groups), maxerr)
print({case:tuple(round(statistics.mean(t),5) for t in zip(*v)) for case,v in gain.items()})

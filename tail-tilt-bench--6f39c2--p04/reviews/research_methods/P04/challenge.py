import gzip,json,sys,itertools,math
from fractions import Fraction
from pathlib import Path
from decimal import Decimal as D, localcontext
from scipy.optimize import minimize_scalar, brentq
from scipy.stats import poisson_binom
from numpy.polynomial.polynomial import polymul
import numpy as np
d=Path(sys.argv[2])
report=json.load(gzip.open(d/'suite.json.gz'))
spec=json.loads(report['input_json'])
inputs={x['name']:x['probabilities'] for x in spec['cases']}
largest=0
rows=[]
for c in report['conditions']:
    name,k=c['name'],c['threshold']
    p=np.array(inputs[name])
    # Explicit elementary generating function and a second independent library PMF.
    mass=np.array([1.])
    for v in p: mass=polymul(mass,[1-v,v])
    truth=sum(mass[k:])
    libsum=poisson_binom.pmf(np.arange(k,len(p)+1),p).sum()
    assert abs(truth/libsum-1)<2e-13
    largest=max(largest,abs(truth/float(c['exact_tail'])-1))
    # For a given positive odds multiplier, recompute normalized proposal, then sum
    # P(S=s)^2/Q(S=s). Matched marginals imply the count statistic suffices.
    def m2(theta):
        a=np.exp(theta)
        q=a*p/(1-p+a*p)
        qmass=np.array([1.])
        for v in q: qmass=polymul(qmass,[1-v,v])
        return sum(mass[k:]**2/qmass[k:])
    for arm,value in c['methods'].items():
        theta=float(value['theta'])
        wanted=m2(theta)
        assert abs(wanted/float(value['second_moment'])-1)<3e-12
    if c['in_band']:
        opt=minimize_scalar(lambda t:math.log(m2(t)),bounds=(0,8),method='bounded')
        def se(m): return (m-truth*truth)**.5
        th=float(c['methods']['matched']['theta'])
        rows.append((name,k,th,opt.x,se(m2(th))/se(m2(opt.x))))
print('15 PMFs, 60 second moments checked; largest relative error in reported right tails:',largest)
print('matched-SD / optimum-SD, improving odds factors:')
for row in rows:print(*row)
# Independent, direct path weighting at non-suite spectrum. No count-based shortcuts.
sys.path.insert(0,sys.argv[1])
import bench
p=[D('.03'),D('.18'),D('.47'),D('.63'),D('.92')]
spec=dict(budget=9,repeats=3,seed=56,cases=[dict(name='irregular',probabilities=p,thresholds=[1,2,3,4,5])])
test=bench.evaluate(spec)
with localcontext() as ctx:
    ctx.prec=90
    for c in test['conditions']:
        k=c['threshold']
        for arm,result in c['methods'].items():
            if result['theta']=='limit':
                assert result['observed_mean']==c['exact_tail'] and result['variance_single']==0
                continue
            a=result['theta'].exp()
            q=[a*x/(1-x+a*x) for x in p]
            m2=D(0)
            for outcome in itertools.product((0,1),repeat=5):
                if sum(outcome)<k:continue
                m=math.prod(px if bit else 1-px for bit,px in zip(outcome,p))
                prop=math.prod(px if bit else 1-px for bit,px in zip(outcome,q))
                m2+=m*m/prop
            assert abs(m2-result['second_moment'])/m2<D('1e-55')
print('20 additional path-enumerated or limiting-arm checks passed')
s=dict(budget=2,repeats=2,seed=7,cases=[dict(name='near-certain',probabilities=[D('.9')]*100,thresholds=[1])])
res=bench.evaluate(s)['conditions'][0]
print('100 components with p=.9, k=1: reports exact_tail=',res['exact_tail'],'plain proposal_miss=',res['methods']['plain']['proposal_miss'])

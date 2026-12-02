"""Separate finite PMF and convex one-parameter second-moment optimum."""
from decimal import Decimal
from fractions import Fraction
from pathlib import Path
from math import exp, log, prod, sqrt, comb
import gzip
import json
import sys
base=Path(sys.argv[1])
spec=json.loads((base/'fixtures/suite.json').read_text(),parse_float=Decimal)
data=json.load(gzip.open(base/'evidence/suite.json.gz','rt'))
count=0
ratios=[]
for case in spec['cases']:
    p=list(map(Fraction,case['probabilities']))
    coeff=[Fraction(1)]
    for prob in p:
        a=[(1-prob)*v for v in coeff]+[Fraction(0)]
        for i,v in enumerate(coeff): a[i+1]+=prob*v
        coeff=a
    if case['name']=='flat':
        assert coeff==[Fraction(comb(24,i)*7**(24-i),8**24) for i in range(25)]
    for k in case['thresholds']:
        tau=float(sum(coeff[k:]))
        row=next(r for r in data['conditions'] if (r['name'],r['threshold'])==(case['name'],k))
        assert abs(float(row['exact_tail'])/tau-1)<1e-12
        if not 1e-8<=tau<=1e-3: continue
        n=len(p); P=list(map(float,p))
        def slope(theta):
            a=exp(theta); mu=sum(a*x/(1-x+a*x) for x in P)
            terms=[float(coeff[s])*exp(-theta*s) for s in range(k,n+1)]
            tail_mean=sum(i*t for i,t in enumerate(terms,k))/sum(terms)
            return mu-tail_mean
        def rse(theta):
            a=exp(theta)
            moment=prod(1-x+a*x for x in P)*sum(float(coeff[s])*exp(-theta*s) for s in range(k,n+1))
            return sqrt((moment/tau**2-1)/spec['budget'])
        lo,hi=0,16
        for _ in range(70):
            mid=(lo+hi)/2
            if slope(mid)<0: lo=mid
            else: hi=mid
        opt=(lo+hi)/2
        match=float(row['methods']['matched']['theta'])
        matched=rse(match); optimal=rse(opt)
        ratio=matched/float(row['methods']['plain']['theory_rse'])
        assert abs(ratio-float(row['se_ratio']))<1e-9
        assert ratio<=sqrt(n*tau/(1-tau)) and opt>match
        count+=1
        ratios.append(matched/optimal)
        print(f'{case["name"]} k={k} tau={tau:.9g} ratio={ratio:.7g} universal_bound={sqrt(n*tau/(1-tau)):.7g} theta_match={match:.6g} theta_opt={opt:.6g} RSE_match/RSE_opt={matched/optimal:.8f}')
print('eligible checked=',count,'n=24 worst possible upper bound=',sqrt(24*.001/.999),'RSE ratio versus exact one-dimensional optimum range=',min(ratios),max(ratios))

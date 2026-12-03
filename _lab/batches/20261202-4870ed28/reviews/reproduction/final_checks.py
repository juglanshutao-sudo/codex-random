"""Independent checks of the final V2/V3 contracts; executed inside an isolated frozen tree."""
from collections import Counter, defaultdict
import csv
from decimal import Decimal
from fractions import Fraction as F
import gzip
import io
from itertools import combinations, product
import json
from math import comb, isclose, sqrt
from pathlib import Path
import statistics
import subprocess
import sys

def table(path):
    with open(path) as f:
        return list(csv.DictReader(f))

def cli(*args):
    return subprocess.check_output([sys.executable,'-B','run.py',*map(str,args)],text=True)

def p01():
    tiny=json.loads(cli('case','inverse','--r',1,'--limit',1,'--p','1e-309'))['summary']
    assert isinstance(tiny['mean_trials'],str) and Decimal(tiny['mean_trials'])==Decimal('1e309')
    actual=json.loads(cli('case','fixed','--cap',300,'--p','.01','--states'))['states'][170]['mass']
    oracle=float(F(comb(300,170)*99**130,100**300))
    assert isclose(actual,oracle,rel_tol=1e-12,abs_tol=0)
    left=json.loads(cli('case','inverse','--r',60,'--limit',80,'--p','.999'))['summary']['tail_mass']
    exact=float(sum(F(comb(80,j)*999**j,1000**80) for j in range(60)))
    assert isclose(left,exact,rel_tol=1e-12,abs_tol=0)
    print(f'Former boundaries: mean r=L=1,p=1e-309 -> {tiny["mean_trials"]} (string); fixed (300,.01,170) mass={actual} vs rational {oracle}; inverse (60,80,.999) omitted mass={left} vs rational {exact}.')
    n=0; err=0
    for r in table('reproduced/matched.csv'):
        p=F(r['p']); hits=int(r['r']); cap=int(r['cap'] or 0)
        if r['design']=='inverse':
            cost=hits/p
        else:
            prob=[F(1)]+[F(0)]*(hits-1)
            cost=F(0)
            for _ in range(cap):
                cost+=sum(prob)
                prob=[(1-p)*prob[0]]+[(1-p)*prob[j]+p*prob[j-1] for j in range(1,hits)]
        lo=cost.numerator//cost.denominator
        mix=cost-lo
        mse=p*(1-p)*((1-mix)/lo+mix/(lo+1))
        assert int(r['n_low'])==lo and int(r['n_high'])==lo+int(mix!=0)
        for field,value in [('prob_high',mix),('target_cost',cost),('mean_trials',cost),('mse_proportion',mse)]:
            error=abs(float(r[field])-float(value))
            assert isclose(float(r[field]),float(value),rel_tol=8e-13,abs_tol=1e-15)
            err=max(error,err)
        n+=1
    assert n==54
    print(f'All {n} matched designs: exact finite live-state recursion (or r/p), adjacent sizes, weight and fixed-sample mixture MSE agree. Largest absolute table-rounding discrepancy {err:.3g}.')
    too_large=subprocess.run([sys.executable,'-B','run.py','case','inverse','--r','1','--p','.001','--limit','1','--match-cost'],capture_output=True,text=True)
    assert too_large.returncode==2 and '512' in too_large.stderr
    print('True cost 1000 with --match-cost: exit 2 and explicit [1,512] bound.')

def p02():
    def hists(pairs):
        flat=[v for p in pairs for v in p]
        paired=Counter(sum(sign*(l-r) for sign,(l,r) in zip(signs,pairs)) for signs in product((-1,1),repeat=len(pairs)))
        balanced=Counter(2*sum(choice)-sum(flat) for choice in combinations(flat,len(pairs)))
        return paired,balanced
    def tails(h,x):
        return sum(n for s,n in h.items() if abs(s)>=abs(x))
    def risks(paired,balanced,alpha):
        return [F(sum(n for x,n in paired.items() if F(tails(h,x),sum(h.values()))<=alpha),sum(paired.values())) for h in (paired,balanced)]
    spec=json.loads(Path('examples/study.json').read_text())
    distributions=table('reproduced/distribution.csv')
    no_obs=0
    for key,pairs in spec['cases'].items():
        paired,balanced=hists(pairs)
        for row in (r for r in distributions if r['case']==key):
            s=int(row['score'])
            reachable=paired[s]>0
            assert row['paired_reachable']==str(reachable)
            for label,h in [('paired',paired),('balanced',balanced)]:
                assert [int(row[label+'_'+f]) for f in ('count','total','tail')]==[h[s],sum(h.values()),tails(h,s)]
                if reachable:
                    assert F(row[label+'_p'])==F(tails(h,s),sum(h.values()))
                else:
                    assert row[label+'_p']==''
            no_obs+=not reachable
    assert len(distributions)==117 and no_obs==50
    print('Every one of 117 fixed-design score rows verified by labelled enumeration; exactly 50 unreachable paired scores emit blank p fields for both tests.')
    def labels(pool):
        if not pool:
            yield ()
            return
        for j in range(1,len(pool)):
            pair=tuple(sorted((pool[0],pool[j])))
            for rest in labels(pool[1:j]+pool[j+1:]):
                yield (pair,)+rest
    spec=json.loads(Path('examples/matchings.json').read_text())
    rows=table('reproduced/matching-structures.csv')
    sums=table('reproduced/matching-marginals.csv')
    for pool,vals in spec['pools'].items():
        observed=Counter(tuple(sorted(pairs)) for pairs in labels(tuple(vals)))
        total=sum(observed.values())
        selected=[r for r in rows if r['pool']==pool]
        aggregate=defaultdict(lambda:[F(0),F(0)])
        for r in selected:
            pairs=tuple(map(tuple,json.loads(r['structure'])))
            mult=observed[pairs]; alpha=F(r['alpha'])
            assert mult==int(r['labelled_matchings']) and F(r['matching_probability'])==F(mult,total)
            risk=risks(*hists(pairs),alpha)
            assert risk==[F(r['paired_risk']),F(r['balanced_risk'])]
            for i in range(2):
                aggregate[alpha][i]+=F(mult,total)*risk[i]
        for r in (r for r in sums if r['pool']==pool):
            assert aggregate[F(r['alpha'])]==[F(r['marginal_paired_risk']),F(r['marginal_balanced_risk'])]
        print(f'{pool}: traversed all {total} labelled perfect matchings, {len(observed)} structures, {len(selected)} structure/threshold rows and all five marginals verified.')
    assert len(rows)==645 and len(sums)==10

def p03():
    ns=[(2,2,2,2,8),(1,1,1,1,5,7)]
    with Path('own.csv').open('w',newline='') as f:
        w=csv.writer(f); w.writerow(('group','category','count'))
        for g,counts in enumerate(ns):
            for j,n in enumerate(counts):
                w.writerow((g,j,n))
    actual=list(csv.DictReader(io.StringIO(cli('chance','own.csv','--fraction','--depth',*range(17)))))
    for row in actual:
        m=int(row['depth'])
        h=[]
        for counts in ns:
            pop=[j for j,n in enumerate(counts) for _ in range(n)]
            h.append(Counter(len(set(s)) for s in combinations(pop,m)))
        joint=Counter()
        for k,n in h[0].items():
            for j,l in h[1].items():
                joint[(k>j)-(k<j)]+=n*l
        assert [F(row[key]) for key in ('fraction_lt','fraction_eq','fraction_gt')]==[F(joint[i],comb(16,m)**2) for i in (-1,0,1)]
    near=next(csv.DictReader(io.StringIO(cli('compare','examples/near_tie.csv','--depth',51,'--fraction'))))
    assert near['sign_a_b']=='1' and float(near['delta_a_b'])>0 and F(near['exact_delta_fraction'])==F(1,comb(100,51))
    tim=table('scale-new.csv'); base=table('evidence/extension/scale.csv')
    assert [(r['operation'],r['verified_result']) for r in tim]==[(r['operation'],r['verified_result']) for r in base]
    assert all(float(r['seconds'])>=0 for r in tim)
    print(f'Independent labelled convolution: 51 exact single-draw probabilities for own two-crossing example matched; near tie exactly {near["exact_delta_fraction"]}.')
    print(f'All {len(tim)} benchmarking outputs match on operation and result, including 3/2 for depth 500,000,000. Machine timing recorded separately.')

def p04():
    import numpy as np
    estimates=table('reproduced/estimates.csv')
    group=defaultdict(dict)
    for row in estimates:
        key=tuple(row[f] for f in ('k','risk','carry','model','repeat'))
        group[key][row['design']]=float(row['error']) if row['estimable']=='1' else None
    per=defaultdict(list)
    for key,arms in group.items():
        per[key[:-1]].append((arms['cyclic'],arms['williams']))
    matched=table('paired/paired-summary.csv')
    for row in matched:
        pairs=per[tuple(row[f] for f in ('k','risk','carry','model'))]
        counts=Counter((c is not None,w is not None) for c,w in pairs)
        assert [int(row[k]) for k in ('both','only_cyclic','only_williams','neither')]==[counts[p] for p in [(1,1),(1,0),(0,1),(0,0)]]
        both=[(c,w) for c,w in pairs if c is not None and w is not None]
        diffs=[w*w-c*c for c,w in both]
        metrics=[sqrt(statistics.mean(c*c for c,w in both)),sqrt(statistics.mean(w*w for c,w in both)),statistics.mean(diffs),statistics.stdev(diffs)/sqrt(len(diffs))]
        assert all(isclose(float(row[f]),x,abs_tol=1e-13) for f,x in zip(('rmse_cyclic','rmse_williams','mean_squared_error_difference','paired_mcse'),metrics))
    schedules=defaultdict(list)
    for row in table('sensitivity/schedule-cells.csv'):
        schedules[(int(row['k']),row['design'])].append((int(row['subject'])-1,int(row['period'])-1,int(row['current']),int(row['previous']) if row['previous'] else -1))
    def weights(key,periods,first,last,adjusted):
        k=key[0]
        raw=np.array([v for v in schedules[key] if v[1]<periods])
        s,p,t,b=raw.T
        X=np.hstack([np.eye(2*k)[s],np.eye(k)[p],np.eye(k)[t]])
        contrast=np.zeros(4*k); contrast[3*k+first]=-1; contrast[3*k+last]=1
        if adjusted:
            X=np.hstack([X,(b[:,None]==np.arange(k))])
            contrast=np.concatenate([contrast,np.zeros(k)])
        w=np.linalg.lstsq(X.T,contrast,rcond=None)[0]
        return w, np.max(np.abs(X.T@w-contrast))<1e-10,b
    prefixes=table('sensitivity/prefix-contrasts.csv')
    for row in prefixes:
        k=int(row['k'])
        w,est,b=weights((k,row['design']),int(row['periods']),int(row['first']),int(row['last']),True)
        assert est==(row['adjusted_estimable']=='1')
        assert (abs(np.linalg.norm(w)-float(row['noise_sd']))<1e-10) if est else row['noise_sd']==''
    carries=table('sensitivity/carry-grid.csv')
    for row in carries:
        k=int(row['k'])
        w,est,b=weights((k,row['design']),k,int(row['first']),int(row['last']),False)
        pred=w@(b==int(row['spike']))
        assert est and all(abs(pred-float(row[f]))<1e-10 for f in ('omitted_bias','formula_bias'))
    print(f'Independent common-replicate calculation of four estimability counts, RMSEs, loss differences and MCSE on all {len(matched)} groups; {len(group)} paired trial rows.')
    print(f'Full indicator-matrix SVD verified all {len(carries)} carryover contrasts and {len(prefixes)} prefix estimability/standard-deviation entries.')
    
{'P01':p01,'P02':p02,'P03':p03,'P04':p04}[sys.argv[1]]()

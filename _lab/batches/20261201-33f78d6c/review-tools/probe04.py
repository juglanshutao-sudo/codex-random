from pathlib import Path
from fractions import Fraction as F
import csv, gzip, math, itertools, collections, statistics as st
from scipy.stats import binomtest
root=Path.cwd(); d=next(root.glob('strata-*'))/'evidence/main'
census=list(csv.DictReader((d/'census.csv').open()))
summary={(r['outcome'],r['labels'],int(r['budget']),r['method']):r for r in csv.DictReader((d/'summary.csv').open())}
vals=collections.defaultdict(list)
with gzip.open(d/'draws.csv.gz','rt') as f:
    for r in csv.DictReader(f):
        vals[(r['outcome'],r['labels'],int(r['budget']),r['method'])].append(float(r['estimate']))
mx=0; maxse=0
for key,row in summary.items():
    y=[float(r[key[0]]) for r in census]; true=st.mean(y)
    base=(1/key[2]-1/len(y))*st.variance(y)
    ratios=[(e-true)**2/base for e in vals[key]]
    mx=max(mx,abs(st.mean(ratios)-float(row['ratio'])))
    maxse=max(maxse,abs(st.stdev(ratios)/math.sqrt(len(ratios))-float(row['ratio_mcse'])))
print('48 empirical MSE ratios max delta',mx,'SE max delta',maxse)
for lbl in ('clean','shuffled'):
    N=[sum(int(r[lbl])==h for r in census) for h in range(4)]
    K=[sum(int(r['rare']) for r in census if int(r[lbl])==h) for h in range(4)]
    for budget in (48,192):
        design_mse=F(0); miss=F(0); scenarios=0
        for pilot in itertools.product(*[range(min(4,k)+1) for k in K]):
            scenarios+=1; prob=F(1)
            for n,k,p in zip(N,K,pilot): prob*=F(math.comb(k,p)*math.comb(n-k,4-p),math.comb(n,4))
            if sum(pilot)==0: miss+=prob
            rem=[n-4 for n in N]; s2=[F(p*(4-p),12) for p in pilot]
            if not any(s2): s2=[F(1)]*4
            ns=[1]*4
            while sum(ns)<budget-16:
                scores=[(F((size*size)*s,nn*(nn+1)),-F(nn,size),-h) for h,(size,s,nn) in enumerate(zip(rem,s2,ns)) if size>nn]
                ns[-max(scores)[2]]+=1
            cv=F(0)
            for M,k,p,n in zip(rem,K,pilot,ns):
                kk=k-p
                sv=F(kk*(M-kk),M*(M-1))
                cv+=F(M,1200)**2*(F(1,n)-F(1,M))*sv
            design_mse+=prob*cv
        srs=(F(1,budget)-F(1,1200))*F(6*1194,1200*1199)
        r=summary[('rare',lbl,budget,'pilot')]
        count=round(float(r['pilot_miss_rate'])*int(r['reps']))
        ci=binomtest(count,int(r['reps'])).proportion_ci(method='exact')
        print(lbl,K,budget,'E[MSE]/SRS',float(design_mse/srs),'MC95',r['ratio_lo95'],r['ratio_hi95'],'miss exact',float(miss),'observed',count,'binomCI',ci,'scenarios',scenarios)

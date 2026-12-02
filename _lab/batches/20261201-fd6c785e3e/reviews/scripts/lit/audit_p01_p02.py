"""Check P01 and P02 numerical evidence against an external rational/SciPy implementation."""
from argparse import ArgumentParser
from csv import DictReader
from collections import Counter,defaultdict
from fractions import Fraction as F
from itertools import product
from pathlib import Path
from scipy.stats import binom
from scipy.special import betaln,betaincinv
from scipy.optimize import brentq
import numpy as np, math
parser=ArgumentParser(description=__doc__)
parser.add_argument("checkout", type=Path, help="directory containing both frozen project directories")
root=parser.parse_args().checkout
def sign(x): return ('negative','zero','positive')[(x>0)-(x<0)+1]
fields=['a1','a2','b1','b2']
c=Counter()
keys=set()
for q in DictReader((root/'rate-reversal--fd6--p01/data/trials.csv').open()):
    rates=tuple(F(q[f])/4 for f in fields)
    w=F(q['weight1_quarters'])/4
    j=fields.index(q['mask'])
    key=(rates,w,j)
    assert key not in keys
    keys.add(key)
    def contrast(t): return w*(t[0]-t[2])+(1-w)*(t[1]-t[3])
    cs=[contrast(rates[:j]+(k,)+rates[j+1:]) for k in (F(0),F(1))]
    lo,hi=sorted(cs)
    label=sign(lo) if sign(lo)==sign(hi) else 'abstain'
    t=sign(contrast(rates))
    assert (t,lo,hi,label,sign(cs[0]))==(q['truth_sign'],F(q['lower']),F(q['upper']),q['bounds_call'],q['zero_fill_call'])
    avail=[]
    for i in (0,2):
        terms=[(rates[k],v) for k,v in zip((i,i+1),(w,1-w)) if k!=j]
        avail.append(sum(a*v for a,v in terms)/sum(v for _,v in terms))
    assert sign(avail[0]-avail[1])==q['available_case_call']
    for m in ('bounds','zero_fill','available_case'):
        val=q[m+'_call']
        c[m+'_'+('abstain' if val=='abstain' else 'correct' if val==t else 'wrong')]+=1
    c['directional_zero_fill']+=q['zero_fill_call']!='zero'
    c['directional_bounds']+=label in ('positive','negative')
assert len(keys)==5**4*3*4
print(len(keys),sorted(c.items()))
n=100
s=np.arange(n+1)
for row in DictReader((root/'stopping-ledger--fd6--p02/evidence/conditions.csv').open()):
    p=float(row['p'])
    looks={'all':set(range(10,101)),'tenth':set(range(10,101,10)),'final':{100}}[row['cadence']]
    live=np.ones((2,1)); common=0
    for i in range(1,101):
        live=np.pad(live*p,((0,0),(1,0)))+np.pad(live*(1-p),((0,0),(0,1)))
        if i not in looks: continue
        ks=np.arange(i+1)
        lrm=betaln(ks+.5,i-ks+.5)-betaln(.5,.5)-ks*math.log(p)-(i-ks)*math.log1p(-p)
        miss=np.array([np.minimum(binom.cdf(ks,i,p),binom.sf(ks-1,i,p))<.025,lrm>math.log(20)])
        common+=live[0][miss[1] & (miss[0] | (i==100))].sum()
        live[miss]=0
    simple_miss=miss@binom.pmf(s,n,p)
    left=np.r_[0,betaincinv(s[1:],n-s[1:]+1,.025)]
    cpwidth=1-left[::-1]-left
    def mixlo(k):
        if k==0:return 0
        def rootp(q):
            return betaln(k+.5,n-k+.5)-betaln(.5,.5)-k*math.log(q)-((n-k)*math.log1p(-q) if k<n else 0)-math.log(20)
        return brentq(rootp,1e-40,k/n,xtol=1e-15)
    lo=np.array([mixlo(k) for k in s])
    mwidth=1-lo[::-1]-lo
    vals={ 'cp_ever':1-live[0].sum(),'mixture_ever':1-live[1].sum(),'mixture_miss_at_cp_stop':common,
        'cp_final_miss':simple_miss[0],'mixture_final_miss':simple_miss[1],
        'cp_final_mean_width':cpwidth@binom.pmf(s,n,p), 'mixture_final_mean_width':mwidth@binom.pmf(s,n,p)}
    err=max(abs(float(row[key])-val) for key,val in vals.items())
    assert err<1e-13,(row,err)
    print(row['cadence'],p,'max abs diff',format(err,'.4g'), ('primary '+str(vals) if p==.5 and row['cadence']=='all' else ''))

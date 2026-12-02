"""Run from interval-bench snapshot; count dependencies in actual held-out counts."""
from fractions import Fraction as Q
from pathlib import Path
import sys
import numpy as np
from scipy.stats import beta, binom
sys.path.insert(0, str(Path.cwd()))
from intervals import prior, posterior, beta_difference

xs=[0,1,4,4,6]
rates=[Q(x,10) for x in xs]
mu=sum(rates)/len(rates)
v=sum((r-mu)**2 for r in rates)/4
noise=sum(r*(1-r)/9 for r in rates)/5
print("true prior center/concentration:",mu,mu*(1-mu)/(v-noise)-1)
for own in (0,10):
    x=np.array([own,*xs])
    a,b=prior(x,np.full(6,10),16)
    print("own, prior a, b",own,a[0]/100,b[0]/100)
data=np.load('results/counts.npz')
total=0
for index,key in enumerate(data.files):
    sample=data[key].astype(np.int64)
    disagreements=0
    for arm in (0,1):
        n=([10,25,80][index//9] if index<27 else [10,25][arm])
        ns=np.full(6,n)
        x=sample[:,arm]; a,b=prior(x,ns,16)
        for j in range(6):
            z=x.copy(); z[:,j]=0
            c,d=prior(z,ns,16)
            disagreements+=int(((a[:,j]!=c[:,j])|(b[:,j]!=d[:,j])).sum())
    total+=disagreements
    if disagreements: print("case", index, "inconsistent heldout fitted priors",disagreements)
print("total inconsistent heldout fitted priors",total)
tail=.05/168
print("exact Bonferroni one-sided limits on 9/20000",
      beta.ppf(tail,9,19992),beta.isf(tail,10,19991))

from itertools import product
from pathlib import Path
from math import exp
from csv import DictReader
from sys import argv
import numpy as np
from scipy.sparse import coo_matrix
from mpmath import mp
mp.dps=50
root=Path(argv[1])
for r in DictReader((root/'evidence/extended/summary.csv').open()):
    n=int(r['length']); nsteps=int(r['horizon']); kernel=r['kernel']
    states=list(product((-1,1),repeat=n)); ix={x:i for i,x in enumerate(states)}
    magnet=np.array([sum(x)/n for x in states])
    rows=[]; cols=[]; probs=[]
    for i,x in enumerate(states):
        for j in range(n):
            delta=2*x[j]*(x[(j-1)%n]+x[(j+1)%n])
            q=min(1,exp(-delta)) if kernel=='metropolis' else 1/(1+exp(delta))
            other=ix[x[:j]+(-x[j],)+x[j+1:]]
            rows.extend((other,i));cols.extend((i,i));probs.extend((q/n,(1-q)/n))
    M=coo_matrix((probs,(rows,cols)),shape=(2**n,2**n)).tocsr()
    p=np.zeros(2**n);p[-1]=1
    last=0; mm=0.0
    for t in range(nsteps+1):
        val=magnet@p
        if abs(val)>0.05:last=t
        if kernel=='heatbath':
            analytic=(1-(1-mp.tanh(2))/n)**t
            mm=max(mm,float(abs(analytic-val)))
        p=M@p
    assert int(r['magnetization_t'])==last+1
    print(n,kernel,'M time',last+1,'max HB closed-form residual',mm if kernel=='heatbath' else 'n/a')

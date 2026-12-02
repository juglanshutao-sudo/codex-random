"""Independent sensitivity audit on fixed results and exchange/invariance checks."""
import csv, random, sys
from pathlib import Path
from statistics import mean
import numpy as np
from scipy.stats import binom
sys.path.insert(0,str(Path.cwd()))
from intervals import prior
def load(name): return list(csv.DictReader((Path('results')/name).open()))
train=load('training.csv')
selected=min((r for r in train if float(r['worst'])>=.94),key=lambda r:float(r['width']))
assert (int(selected['cap']),float(selected['alpha']))==(16,.05)
r=load('cells.csv')
b=[x for x in r if x['method']=='borrow']
# Reject H0: coverage>=.93 in a one-sided exact binomial test at size .05/168.
below=[x for x in b if binom.cdf(int(x['hits']),int(x['reps']),.93)<.05/168]
assert len(below)==10 and all(int(x['line'])==6 for x in below)
print('training lock',selected['cap'],selected['alpha'],'bonferroni rejects all',len(below),'non-extreme', sum(x['scenario']!='extreme' for x in below))
for exclude in ('','extreme'):
    filtered=[x for x in r if x['scenario']!=exclude]
    width={m:mean(float(x['width']) for x in filtered if x['method']==m) for m in ('borrow','newcombe')}
    print('width reduction exclude',exclude or 'nothing',1-width['borrow']/width['newcombe'])
rng=random.Random(20261202); checks=0
for case in range(120):
    sizes=([rng.choice([4,9,23,10**5])]*6 if case%2==0 else [rng.randint(2,20) for _ in range(6)])
    trial=[rng.randrange(n+1) for n in sizes]
    perm=list(range(6));rng.shuffle(perm)
    a,b=prior(np.array(trial),np.array(sizes),16)
    pa,pb=prior(np.array(trial)[perm],np.array(sizes)[perm],16)
    assert list(pa)==list(a[perm]) and list(pb)==list(b[perm])
    for j in range(6):
        for target in (0,sizes[j]):
            xt=trial[:];xt[j]=target
            aa,bb=prior(np.array(xt),np.array(sizes),16)
            assert (aa[j],bb[j])==(a[j],b[j])
            checks+=1
print('peer-only checks',checks,'line permutations',120)

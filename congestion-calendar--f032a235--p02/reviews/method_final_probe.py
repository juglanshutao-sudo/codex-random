"""Blind reselect parameters from training and audit scheduling budgets and factor sensitivity."""
from fractions import Fraction as F
from pathlib import Path
import csv, json
from statistics import mean
def rows(name):
    return list(csv.DictReader((Path('results')/name).open()))
train,test,draws,j30=map(rows,['train.csv','test.csv','draws.csv','j30.csv'])
assert not ({r['seed'] for r in train}&{r['seed'] for r in test})
def avg(data,key):
    return mean(F(int(r[key]),int(r['bound'])) for r in data)
def select(data):
    return (min(['tail','successors','scarce'],key=lambda k:avg(data,k)),min('1234',key=lambda k:avg(data,k)))
full=select(train)
assert full==('tail','4')
print('chosen',full,'leave-one-training-cell choices',{select([r for r in train if r['cell']!=cell]) for cell in {r['cell'] for r in train}})
for rule in ['tail','switch','random','successors','scarce']:
    subset=[r for r in draws if r['rule']==rule]
    by_seed={}
    for r in subset:
        by_seed.setdefault(r['seed'],[]).append(r)
    for t in test:
        attempts=sorted(by_seed[t['seed']],key=lambda r:int(r['draw']))
        assert len(attempts)==4 and [int(a['draw']) for a in attempts]==[0,1,2,3]
        assert int(t[rule+'4'])==min(int(a['makespan']) for a in attempts)
        assert int(t[rule])==int(attempts[0]['makespan'])
        assert all(a['tie_seed']==str(10*int(t['seed'])+int(a['draw'])) or
                   (not a['tie_seed'] and rule!='random' and int(a['draw'])==0) for a in attempts)
print('budget checks',len(draws),'draws')
classes=sorted({int(r['cell']) for r in test})
gains={k:[100*(int(r['tail'])-int(r['switch']))/int(r['tail']) for r in test if int(r['cell'])==k] for k in classes}
omit=[mean(v for g,vs in gains.items() if g!=k for v in vs) for k in classes]
print('mean %, remove one of 24 fixed holdout cells', min(omit),max(omit))
print('single-pass external fixed/equal/switch better',sum(int(r['fixed'])<int(r['switch']) for r in j30),sum(r['fixed']==r['switch'] for r in j30),sum(int(r['fixed'])>int(r['switch']) for r in j30))

"""A critical-path formula independent of the project's two-clock recurrence."""
from pathlib import Path
from itertools import permutations
from statistics import mean
import csv, sys
sys.path.insert(0,str(Path.cwd()))
from experiment import instance
from tandem import Shop, improve, starts
def score(order,shop,scale):
    jobs={j['id']:j for j in shop['jobs']}
    durations=[[],[]]
    last=None
    for job in order:
        j=jobs[job]
        f=j['family']
        for i,m in enumerate(('m1','m2')):
            durations[i].append(j[m]+(shop['setup'][m][last][f]*scale if last is not None else 0))
        last=f
    a,b=durations
    return max(sum(a[:k+1])+sum(b[k:]) for k in range(len(a)))
rows=list(csv.DictReader(Path('replay/paired.csv').open()))
for row in rows:
    s,level=map(int,(row['shop_seed'],row['scale']))
    d=instance(s)
    orders=permutations(sorted(j['id'] for j in d['jobs']))
    scored=sorted((score(o,d,level),o) for o in orders)
    opt,w=scored[0]
    assert opt==int(row['opt']) and ' '.join(w)==row['opt_order']
    assert sum(v==opt for v,o in scored)==int(row['opt_ties'])
    for key in ('johnson','family'):
        for end in ('start','end'):
            assert score(row[key+'_'+end].split(),d,level)==int(row[key+'_'+end+'_makespan'])
print('80 instances x 720 critical paths; optima, first witnesses, tie counts, both starts and finishes match.')
for seed in (1,3,11,47,82):
    vals=[]
    for level in (1,8):
        delta=[]
        for row in rows:
            if int(row['scale'])!=level:continue
            shop=Shop(instance(int(row['shop_seed'])),level)
            seeds=starts(shop)
            a,b=[improve(shop,seeds[k],24,seed)['end_makespan'] for k in ('johnson','family')]
            delta.append(100*(a-b)/int(row['opt']))
        vals.append(mean(delta))
    print('move seed',seed,'delta at 1x,8x',*vals)

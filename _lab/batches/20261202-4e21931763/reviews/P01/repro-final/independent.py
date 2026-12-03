"""Independently integrate the event-selection circle and reduce all paired raw rows."""
import csv, gzip, json, math
from collections import Counter
from pathlib import Path

def circle_probability(m,delta,cut,rule):
    # Each membership test changes at a wrap or an intercept with the cutoff.
    breaks = {0.,1.}
    for j in range(m):
        breaks.update(((-j*delta)%1.,(cut-j*delta)%1.))
    limits = sorted(breaks)
    mass = 0.
    for a,b in zip(limits,limits[1:]):
        pos = [(0.5*(a+b)+j*delta)%1. for j in range(m)]
        if rule(pos) >= cut:
            mass += b-a
    return mass

design=json.loads(Path('data/cluster-design.json').read_text())
n,alpha=design['specimens'],design['alpha']
counts=Counter()
with gzip.open('evidence/cluster-outcomes.csv.gz','rt') as f:
    for row in csv.DictReader(f):
        key=(int(row['independent_events']),float(row['offset']))
        for method,prefix in [('all_specimens','all'),('one_per_event','one_per_event')]:
            counts[(*key,method,'covered')]+=int(row[prefix+'_covered'])
            counts[(*key,method,'outside')]+=int(row[prefix+'_outside'])
            counts[(*key,method,'repeats')]+=1
rows=list(csv.DictReader(open('evidence/clusters.csv')))
for r in rows:
    k,d,method=int(r['independent_events']),float(r['offset']),r['method']
    count=n if method=='all_specimens' else k
    selector=max if method=='all_specimens' else lambda z:z[0]
    individual=circle_probability(n//k,d,alpha**(1/count),selector)
    exact=1-(1-individual)**k
    assert math.isclose(exact,float(r['exact']),abs_tol=1e-12)
    for name in ('covered','outside','repeats'):
        assert counts[k,d,method,name]==int(r[name])
    finite=int(r['repeats'])-int(r['outside'])
    assert math.isclose(float(r['finite_conditional_coverage']), (int(r['covered'])-int(r['outside']))/finite)
m,delta,threshold=8,.02,alpha
for name,rule in [('first',lambda z:z[0]),('lowest',min),('highest',max)]:
    print(name, 'one event / gap 1.6m theoretical coverage',round(circle_probability(m,delta,threshold,rule),6))
assert math.isclose(circle_probability(8,.02,.05,min),.81)
print('Independent arc-length integration and paired outcome reduction match all',len(rows),'cells.')

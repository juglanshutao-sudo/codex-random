"""Audit the frozen run using event miss sets and independent reconstruction of every seed."""
import csv
from collections import Counter
import gzip
import json
from pathlib import Path
from random import Random
import sys


def event_hit_length(threshold, m, delta):
    # Integrate the hit indicator between every discontinuity of the wrapped translates.
    cut = {0., 1.}
    for j in range(m):
        cut.update([(-j*delta)%1, (threshold-j*delta)%1])
    edges = sorted(cut)
    return sum(b-a for a,b in zip(edges,edges[1:])
               if any(((a+b)/2+j*delta)%1 >= threshold for j in range(m)))


root = Path(sys.argv[1])
cfg = json.loads((root/'data/cluster-design.json').read_text())
tallies = Counter()
with gzip.open(root/'evidence/cluster-outcomes.csv.gz','rt') as f:
    for row in csv.DictReader(f):
        k, delta, seed = int(row['independent_events']), float(row['offset']), int(row['seed'])
        random = Random(seed)
        centers = [random.random() for _ in range(k)]
        all_z = [(u+j*delta)%1 for u in centers for j in range(cfg['specimens']//k)]
        for name, samples, key in [('all_specimens',all_z,'all'),('one_per_event',centers,'one_per_event')]:
            bound = max(samples)*cfg['truth_m']/cfg['alpha']**(1/len(samples))
            cover, beyond = bound>=cfg['truth_m'], bound>cfg['top_m']
            assert int(row[key+'_covered'])==cover and int(row[key+'_outside'])==beyond
            tallies[k,delta,name,'covered']+=cover
            tallies[k,delta,name,'outside']+=beyond
            tallies[k,delta,name,'finite_covered']+=cover and not beyond
archive = list(csv.DictReader((root/'evidence/clusters.csv').open()))
for r in archive:
    k, delta, name = int(r['independent_events']),float(r['offset']),r['method']
    m = cfg['specimens']//k if name=='all_specimens' else 1
    q = cfg['alpha']**(1/(k*m))
    exact = 1-(1-event_hit_length(q,m,delta))**k
    assert abs(exact-float(r['exact'])) < 1e-14
    for key in ['covered','outside','finite_covered']:
        assert tallies[k,delta,name,key]==int(r[key])
    assert abs(int(r['finite_covered'])/int(r['finite'])-float(r['finite_conditional_coverage'])) < 1e-13
    if k==1 and delta==.00025 or k==8 and delta==.02:
        print(k,delta,name,'exact',format(exact,'.8f'),'covered',r['covered'],'beyond',r['outside'],'finite hits',r['finite_covered'],'of',r['finite'])
print('192000 paired populations; 16 analytic probabilities verified by circle partition')

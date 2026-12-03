"""Audit published aggregate rates and paired differences from the raw replicate table."""
from collections import defaultdict
import csv
import gzip
import json
from pathlib import Path
import sys
from statistics import mean, stdev
from math import isclose, sqrt

folder=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[1]/'evidence/study'
config=json.loads((folder/'settings.json').read_text())
groups=defaultdict(dict)
with gzip.open(folder/'replicates.csv.gz','rt',newline='') as source:
    for r in csv.DictReader(source):
        key=(r['law'],r['mode'],r['n'],r['method'])
        rep=int(r['rep'])
        assert rep not in groups[key]
        groups[key][rep]=r

def equal(a,b):
    assert isclose(float(a),float(b),abs_tol=2e-13), (a,b)

with (folder/'summary.csv').open() as source:
    summaries=list(csv.DictReader(source))
assert len(groups)==len(summaries)==2*3*len(config['n'])*3
for s in summaries:
    key=(s['law'],s['mode'],s['n'],s['method'])
    data=groups[key]
    assert set(data)==set(range(config['reps']))
    q=float(s['true_q'])
    covered=[]
    estimates=[]
    two=semi=both=0
    for row in data.values():
        lo=float(row['lo'])
        hi=float(row['hi']) if row['hi'] else float('inf')
        assert lo<=hi
        flag=int(lo<=q<=hi)
        assert flag==int(row['cover'])
        covered.append(flag)
        if row['point']:
            equal(float(row['point'])-q,row['error'])
            estimates.append(float(row['error']))
        two+=row['ci_type']=='two_sided'
        semi+=row['ci_type'] in ('lower_open','upper_open')
        both+=row['ci_type']=='both_open'
    for field,rate in [('coverage',mean(covered)),('point_rate',len(estimates)/len(data)),
                       ('two_sided',two/len(data)),('semi_open',semi/len(data)),('both_open',both/len(data))]:
        equal(rate,s[field])
        sefield='point_mcse' if field=='point_rate' else field+'_mcse'
        equal(sqrt(rate*(1-rate)/len(data)),s[sefield])
    assert two+semi+both==len(data)
    if estimates:
        equal(mean(estimates),s['bias_when_estimated'])
    if len(estimates)>1:
        equal(stdev(estimates)/sqrt(len(estimates)),s['bias_mcse'])

with (folder/'paired.csv').open() as source:
    for row in csv.DictReader(source):
        key=(row['law'],row['mode'],row['n'])
        a,b=(groups[(*key,method)] for method in ('reverse_KM','half_limit'))
        diffs=[int(a[idx]['cover'])-int(b[idx]['cover']) for idx in a]
        equal(mean(diffs),row['coverage_difference'])
        equal(stdev(diffs)/sqrt(len(diffs)),row['paired_mcse'])
print(f"PASS: {len(groups)} method cells, {sum(map(len,groups.values()))} unique replicate results; coverage, availability, errors and paired MCSE reconstructed")

"""Reconstruct all V3 method cells, using CSV fields instead of the estimator."""
import csv
import gzip
from collections import defaultdict
from math import isclose
from pathlib import Path
from statistics import mean, median
import sys

folder=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[1]/'evidence/v3/study'
groups=defaultdict(dict)
with gzip.open(folder/'width_replicates.csv.gz','rt',newline='') as file:
    for r in csv.DictReader(file):
        key=(r['law'],r['mode'],r['n'],r['method'])
        rep=int(r['rep'])
        assert rep not in groups[key]
        q=float(r['true_q'])
        if int(r['issued']):
            lo=float(r['lo'])
            hi=float(r['hi']) if r['hi'] else float('inf')
            strict=not int(r['hi_closed'])
            hit=lo<=q and (q<hi or (q==hi and not strict))
            assert int(hit)==int(r['cover'])
            assert int(lo>0 or bool(r['hi']))==int(r['informative'])
        else:
            assert r['method']=='low_arm_rank' and int(r['n_arm'])==0
            assert not r['width'] and not r['lo'] and int(r['cover'])==int(r['informative'])==0
        groups[key][rep]=r

def equal(a,b):
    assert isclose(float(a),float(b),abs_tol=2e-13),(a,b)

with (folder/'width_summary.csv').open() as file:
    summaries=list(csv.DictReader(file))
assert len(summaries)==len(groups)
for s in summaries:
    key=tuple(s[k] for k in ('law','mode','n','method'))
    rows=groups[key]
    n=int(s['reps'])
    assert set(rows)==set(range(n))
    rows=list(rows.values())
    issued=sum(int(r['issued']) for r in rows)
    hits=sum(int(r['cover']) for r in rows)
    inform=sum(int(r['informative'])*int(r['cover']) for r in rows)
    equal(s['issued'],issued)
    equal(s['refusals'],n-issued)
    equal(s['whole_support'],sum(int(r['issued'])-int(r['informative']) for r in rows))
    equal(s['joint_issue_cover'],hits/n)
    equal(s['informative_issue_cover'],inform/n)
    if issued:
        equal(s['cover_given_issued'],hits/issued)
    widths=[float(r['hi'])-float(r['lo']) for r in rows if r['hi']]
    equal(s['finite_width_n'],len(widths))
    if widths:
        equal(s['finite_width_mean'],mean(widths))
        equal(s['finite_width_median'],median(widths))

with (folder/'width_paired.csv').open() as file:
    for r in csv.DictReader(file):
        key=tuple(r[k] for k in ('law','mode','n'))
        a,b=(groups[(*key,m)] for m in ('all_rank','low_arm_rank'))
        diffs=[float(b[i]['width'])-float(a[i]['width']) for i in a if b[i]['width'] and a[i]['width']]
        equal(len(diffs),r['finite_pairs'])
        if diffs:
            equal(mean(diffs),r['width_mean_difference'])
        equal(mean(int(b[i]['cover'])-int(a[i]['cover']) for i in a),r['joint_cover_difference'])
print(f"PASS: {sum(map(len,groups.values()))} raw rows, {len(summaries)} method cells; refusals, strict-boundary coverage, finite widths and paired effects independently rebuilt")

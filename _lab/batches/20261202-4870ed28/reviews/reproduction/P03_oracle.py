"""Enumerate labelled subsets AND aggregate every simulation record independently."""
from collections import defaultdict
import csv
from fractions import Fraction as F
import io
from itertools import combinations
from math import comb
from pathlib import Path
import statistics
import subprocess
import sys

def cmd(*args,expected=0):
    r = subprocess.run([sys.executable,'-B','run.py',*map(str,args)],text=True,capture_output=True)
    if r.returncode != expected:
        raise AssertionError((args, r.returncode,r.stderr))
    return r.stdout if expected==0 else r.stderr.strip()

def csv_case(a,b):
    path=Path('edge.csv')
    with path.open('w',newline='') as f:
        w=csv.writer(f); w.writerow(('group','category','count'))
        for g,ns in [('甲,柜',a),('乙柜',b)]:
            for i,n in enumerate(ns):
                w.writerow((g,'类别'+str(i),n))
    return path

def expected(a):
    vals=[i for i,n in enumerate(a) for _ in range(n)]
    return [F(sum(len(set(x)) for x in combinations(vals,m)),comb(len(vals),m)) for m in range(len(vals)+1)]

a=(2,2,2,2,8,0); b=(1,1,1,1,5,7,0)
path=csv_case(a,b)
oracle=[x-y for x,y in zip(expected(a),expected(b))]
spans=list(csv.DictReader(io.StringIO(cmd('scan',path))))
actual={m:int(row['sign_a_b']) for row in spans for m in range(int(row['first_depth']),int(row['last_depth'])+1)}
assert actual == {m:(d>0)-(d<0) for m,d in enumerate(oracle)}
for row in csv.DictReader(io.StringIO(cmd('compare',path,'--depth',*range(17)))):
    assert abs(float(row['delta_a_b'])-float(oracle[int(row['depth'])])) <= 5.01e-10 and row['group_a']=='甲,柜'
print(f'Enumerated all 65,536 labelled subsets per group; 17 depths. A={a} B={b}.')
print('Two-crossing intervals: '+str([(s['first_depth'],s['last_depth'],s['sign_a_b']) for s in spans]))
print('Depth 17 rejection on N=16:',cmd('compare',path,'--depth',17,expected=2))
zero=list(csv.DictReader(io.StringIO(cmd('compare',csv_case((0,),(0,2)),'--depth',0))))
assert len(zero)==1 and zero[0]['relation']=='standardized_tie' and float(zero[0]['delta_a_b'])==0
print('Empty A population plus explicit zero, positive B: common depth 0 correctly tied; CSV comma and Unicode labels preserved.')
draws=defaultdict(list)
with Path('reproduced/draws.csv').open() as f:
    for row in csv.DictReader(f):
        key=(row['scenario'],row['depth'])
        assert int(row['replicate'])==len(draws[key])+1
        draws[key].append(int(row['richness_a'])-int(row['richness_b']))
with Path('reproduced/summary.csv').open() as f:
    for row in csv.DictReader(f):
        vals=draws[row['scenario'],row['depth']]
        assert len(vals)==400
        assert [int(row[n]) for n in ('draw_a_lt_b','draw_equal','draw_a_gt_b')]==[sum(v<0 for v in vals),vals.count(0),sum(v>0 for v in vals)]
        assert abs(statistics.mean(vals)-float(row['mc_delta']))<=5.01e-10
        assert abs(statistics.stdev(vals)/20-float(row['mc_se']))<=5.01e-10
print(f'Aggregated {sum(map(len,draws.values()))} raw replicates in {len(draws)} cells, exact sign counts and rounded mean/SE all consistent.')

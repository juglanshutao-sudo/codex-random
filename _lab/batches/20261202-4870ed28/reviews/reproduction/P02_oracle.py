"""Independently enumerate labelled assignments and verify all rebuilt table entries."""
from collections import Counter
import csv
from fractions import Fraction as F
from itertools import combinations, product
import json
from math import comb
from pathlib import Path
import subprocess
import sys

def read_csv(name):
    with Path('reproduced',name).open() as f:
        return list(csv.DictReader(f))
def counts(pairs):
    flat = [x for pair in pairs for x in pair]
    base = sum(flat)
    def histogram(assignments):
        return Counter(2*sum(flat[i] for i in treated)-base for treated in assignments)
    return (histogram(product(*(range(2*i,2*i+2) for i in range(len(pairs))))),
            histogram(combinations(range(len(flat)),len(pairs))))
def pval(hist,score):
    return F(sum(n for s,n in hist.items() if abs(s)>=abs(score)),hist.total())
spec = json.loads(Path('examples/study.json').read_text())
distributions, risks = read_csv('distribution.csv'), read_csv('risk.csv')
for name,pairs in spec['cases'].items():
    hists = counts(pairs)
    rows = [r for r in distributions if r['case']==name]
    assert {int(r['score']) for r in rows} == set(hists[0])|set(hists[1])
    for row in rows:
        score = int(row['score'])
        for method,h in zip(('paired','balanced'),hists):
            tail = sum(n for s,n in h.items() if abs(s)>=abs(score))
            assert [int(row[method+'_'+field]) for field in ('count','total','tail')] == [h[score],h.total(),tail]
            assert F(row[method+'_p']) == pval(h,score)
    for row in (r for r in risks if r['case']==name):
        for method,h in zip(('paired','balanced'),hists):
            truth = F(sum(n for s,n in hists[0].items() if pval(h,s) <= F(row['alpha'])), hists[0].total())
            assert truth == F(row[method+'_risk'])
print(f'Labelled enumeration: {len(distributions)} score rows and {len(risks)} two-method risk rows exactly matched.')
def observe(pairs,labels,alpha):
    f = Path('countercase.json')
    f.write_text(json.dumps(dict(pairs=pairs,treated=labels)))
    args = ['run.py','inspect',str(f),'--alpha',alpha]
    out = subprocess.run([sys.executable,'-B',*args],text=True,capture_output=True)
    print(f'{len(pairs)} pairs, alpha={alpha}, exit={out.returncode} {out.stderr.strip()}')
    return out
pairs = [[-3,-3],[1,5],[0,-2],[-2,-2],[3,-1]]
labels = ['L','R','L','R','L']
score = sum((l-r if side=='L' else r-l) for (l,r),side in zip(pairs,labels))
h = counts(pairs)
p = pval(h[0],score)
out = json.loads(observe(pairs, labels, str(p)).stdout)
assert F(out['tests']['paired']['p']) == p and out['tests']['paired']['reject']
print(f'Negative/tied scores inclusive boundary: score={score}, observed paired p and alpha both {p}, rejection=True.')
same = json.loads(observe([[2,2]]*32,['L']*32,'1').stdout)
assert same['tests']['balanced']['reference_assignments'] == comb(64,32)
assert all(x['p']=='1' and x['reject'] for x in same['tests'].values())
print(f'32 all-tied pairs: balanced labelled assignments={comb(64,32)}; both exact p=1.')
budget = observe([[0,2**i] for i in range(18)],['L']*18,'1/20')
assert budget.returncode == 2 and '120000' in budget.stderr

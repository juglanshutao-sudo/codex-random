"""Estimate distances anew and exhaustively condition the real 5-row occurrence matrix."""
import csv
import itertools
import json
import statistics as s
import subprocess
import sys
from pathlib import Path
def metric(order,truth):
    d=sum(truth.index(a)>truth.index(b) for a,b in itertools.combinations(order,2))
    return min(d,len(order)*(len(order)-1)//2-d)
d=Path('evidence/v2/study')
if not d.is_dir():
    d=Path('evidence/v1/study')
trials=[json.loads(line) for line in (d/'trials.jsonl').read_text().splitlines()]
assert len(trials)==320
for t in trials:
    pair=[metric(t[name],t['truth']) for name in ('representative','baseline')]
    assert pair==[t['exact_distance'],t['greedy_distance']]
    assert pair[0]-pair[1]==t['delta']
primary=[r for r in trials if (r['width'],r['fn'],r['fp'])==('short',0,0)]
print('primary n, means, wins/ties/loss',len(primary),s.mean(t['exact_distance'] for t in primary),s.mean(t['greedy_distance'] for t in primary),[sum((r['delta']>0)-(r['delta']<0)==v for r in primary) for v in (-1,0,1)])
first=next(r for r in trials if r['delta']>0)
print('first loss',first['width'],first['fn'],first['fp'],first['seed'],'saved example',json.loads((d/'counterexample/scenario.json').read_text())['seed'])
with open('examples/compiegne.csv') as f:
    rows=list(csv.reader(f))
table={r[0]:list(map(int,r[1:])) for r in rows[1:]}
missing={k:[chr(65+i) for i,v in enumerate(a) if v==0] for k,a in table.items()}
assert missing=={'S-KU':[],'S-BO':[],'S-EM':[],'S-NI':['I'],'S-VA':['I','M','P']}
def gaps(order):
    n=0
    for col in zip(*(table[k] for k in order)):
        on=[i for i,v in enumerate(col) if v]
        if on:
            n+=on[-1]-on[0]+1-len(on)
    return n
orders=list(itertools.permutations(table))
m=min(map(gaps,orders))
opt=[o for o in orders if gaps(o)==m and o.index('S-KU')<o.index('S-VA')]
print('120 directions, optimal orientations with anchor',len(opt),'published order optimal',tuple(['S-KU','S-BO','S-EM','S-NI','S-VA']) in opt)
if Path('next_pair.py').exists():
    actual=json.loads(subprocess.check_output([sys.executable,'next_pair.py','examples/compiegne.csv','--before','S-KU','S-VA'],text=True))
    scores={}
    for a,b in itertools.combinations(sorted(table),2):
        n=sum(o.index(a)<o.index(b) for o in opt)
        if 0<n<len(opt):
            scores[(a,b)]=(n,len(opt)-n)
    best=min(scores,key=lambda k:(max(scores[k]),k))
    assert list(best)==actual['best']['pair'] and tuple(scores[best])==(actual['best']['a_before_b'],actual['best']['b_before_a'])
    print('minimax comparison',best,scores[best],'; tied alternatives',sum(max(v)==max(scores[best]) for v in scores.values()))

"""Run python check.py <project>."""
from collections import Counter
from fractions import Fraction
from itertools import combinations
from pathlib import Path
import json, subprocess, sys
import numpy as np

root=Path(sys.argv[1]).resolve()
def runner(name):
    return [sys.executable,str(root/'aftershock.py'),'frontier',str(name),'--pair','A','D']
bridge=root/'examples/bridge.json'
case=json.loads(bridge.read_text());t=case['treatments']
blocks=list(case['blocks'].values())
def canonical(v):
    return tuple(sorted(tuple(sorted(row)) for row in v))
def svd(groups):
    units=[(s,b) for b,row in enumerate(groups) for s in row]
    X=np.zeros((len(units),len(t)+len(groups)))
    for row,(s,b) in enumerate(units):
        X[row,t.index(s)]=X[row,len(t)+b]=1
    pinv=np.linalg.pinv(X);found={}
    for i,j in combinations(range(len(t)),2):
        contrast=np.zeros(X.shape[1]);contrast[i]=1;contrast[j]=-1
        w=contrast@pinv
        if np.allclose(w@X,contrast,atol=1e-9):found[t[i],t[j]]=w@w
    return found
unique=set();legal=0
for (i,u),(j,v) in combinations([(i,k) for i,row in enumerate(blocks) for k in range(len(row))],2):
    groups=[row[:] for row in blocks]
    if i==j or groups[i][u]==groups[j][v]:continue
    groups[i][u],groups[j][v]=groups[j][v],groups[i][u]
    if any(len(set(row))<len(row) for row in groups):continue
    unique.add(canonical(groups));legal+=1
table=json.loads(subprocess.check_output(runner(bridge)+['--json']))
assert unique=={canonical(x['blocks'].values()) for x in table['outcomes']}
errors=[];counts=Counter()
for answer in table['outcomes']:
    g=list(answer['blocks'].values())
    assert Counter(sum(g,[]))==Counter(sum(blocks,[]))
    errors.append(abs(float(Fraction(answer['intact_selected']))-svd(g)['A','D']))
    cases=[svd(g[:i]+g[i+1:]) for i in range(len(g))]
    minimum=min(map(len,cases));assert minimum==answer['min_estimable'] and (minimum==15)==answer['robust']
    if minimum==15:
        errors.append(abs(max(max(v.values()) for v in cases)-float(Fraction(answer['worst_after_loss']))))
        counts[answer['intact_selected'],answer['worst_after_loss']]+=1
print('swaps, designs, robust groups, maximum SVD discrepancy',legal,len(unique),dict(counts),max(errors))
assert max(errors)<1e-10
cmd=runner(Path(__file__).with_name('partial.json'))
partial=json.loads(subprocess.check_output(cmd+['--json']))
print('worst retained pairs in the incomplete-protection scenario',Counter(x['min_estimable'] for x in partial['outcomes']))
print(subprocess.check_output(cmd,text=True))

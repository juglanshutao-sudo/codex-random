"""Independent LP on note occurrences, including the published C anchor and a shifted start."""
import json
import math
from itertools import combinations
from pathlib import Path
import subprocess
import sys
import tempfile
from scipy.optimize import linprog

project = Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[2]
scores = json.loads((project/'evidence/scores.json').read_text())
names = 'C Db D Eb E F F# G Ab A Bb B'.split()
def minimum(tokens, fixed):
    n = 3*len(tokens)+1
    A, b, C = [], [], []
    bounds = [(None,None)]*n
    bounds[-1] = (0,None)
    previous, first = {}, {}
    for t,token in enumerate(tokens):
        minor = token.endswith('m')
        root = names.index(token.removesuffix('m'))
        semitones = (0,3 if minor else 4,7)
        ratios = (10,12,15) if minor else (4,5,6)
        pc = [(root+x)%12 for x in semitones]
        curr = {p:3*t+i for i,p in enumerate(pc)}
        bounds[3*t] = (-8,8) if t else (0,0)
        for i,j in combinations(range(3),2):
            d = 1200*math.log2(ratios[j]/ratios[i])-100*(semitones[j]-semitones[i])
            for sign in (-1,1):
                row = [0.0]*n
                row[3*t+j],row[3*t+i],row[-1] = sign,-sign,-1
                A.append(row); b.append(sign*d)
        for p,index in curr.items():
            refs = []
            if p in previous:
                refs.append(previous[p])
            if (fixed or t==len(tokens)-1) and p in first:
                refs.append(first[p])
            for ref in refs:
                eq = [0.0]*n
                eq[index] += 1
                eq[ref] -= 1
                C.append(eq)
            first.setdefault(p,index)
        previous=curr
    obj=[0.0]*n
    obj[-1]=1.0
    opt=linprog(obj,A_ub=A,b_ub=b,A_eq=C or None,b_eq=[0.0]*len(C) if C else None,bounds=bounds)
    assert opt.success
    return opt.fun

worst=0
primary=[]
for name, score in scores.items():
    f,a=[minimum(score,v) for v in (True,False)]
    primary.append((name,1-a/f))
    observed=next(r for r in json.loads((project/'evidence/primary.json').read_text())['primary'] if r['loop']==name)
    worst=max(worst,abs(f-observed['fixed']),abs(a-observed['adaptive']))
loop=scores['AC-3'][:-1]
rerooted=loop[1:]+loop[:2]
f,a=[minimum(rerooted,v) for v in (True,False)]
with tempfile.TemporaryDirectory() as tmp:
    p=Path(tmp)/'rerooted.json'
    p.write_text(json.dumps(rerooted))
    actual=[]
    for mode in ('fixed','adaptive'):
        txt=subprocess.check_output([sys.executable,'-B','compass.py','solve',str(p),'--budget','8','--mode',mode],cwd=project,text=True)
        actual.append(json.loads(txt)['metrics']['worst_cents'])
print(json.dumps(dict(original_meeting=sum(rate>=.2 for _,rate in primary),max_primary_abs_discrepancy=worst,
    ac3_original_drop=dict(primary)['AC-3'], rotated_score=rerooted, rotated_lp=[f,a],rotated_cli=actual,
    rotated_drop=1-a/f),indent=2))

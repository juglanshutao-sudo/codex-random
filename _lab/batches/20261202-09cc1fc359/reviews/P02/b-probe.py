"""Decode saved paths and challenge the custom-input stationary solver via CLI."""
import csv
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from fractions import Fraction as Q

import numpy as np

raw=Path('evidence/study')
with np.load(raw/'paths.npz') as f:
    train=np.unpackbits(f['train'],axis=-1,count=27)
    test=np.unpackbits(f['test'],axis=-1,count=27)
    keys={tuple(p):i for i,p in enumerate(f['grid'])}
    starts=list(f['starts']); seeds=list(f['seeds'])
rows=list(csv.DictReader((raw/'paired.csv').open()))
maximum=0
for row in rows:
    idx=(keys[tuple(float(row[key]) for key in ('mix','contrast','balance'))], starts.index(row['initial']),seeds.index(int(row['seed'])))
    def encoded(arr):
        return ((arr[:,:-2]*4+arr[:,1:-1]*2+arr[:,2:]).ravel())
    counts=np.bincount(encoded(train[idx])[:int(row['n'])],minlength=8).reshape(4,2)
    testcode=encoded(test[idx])
    for field,mat,code in [('loss2',counts,testcode),('loss1',counts[:2]+counts[2:],testcode%4)]:
        probabilities=(mat+.5)/(mat.sum(axis=1,keepdims=True)+1)
        delta=abs(float(row[field])+np.log(probabilities.ravel()[code]).mean())
        maximum=max(maximum,delta)
assert maximum < 1e-12
print('recomputed pairs:',len(rows),'maximum loss difference:',maximum)
e=2**-53
matrix=[[.5,.5-e,e,0],[.25,.75,0,0],[e,0,.125,.875-e],[0,0,.25,.75]]
rows_q=[[Q(x) for x in row] for row in matrix]
weights=[Q(1),2-4*Q(e),Q(1),Q(7,2)-4*Q(e)]
ans=[x/sum(weights) for x in weights]
assert all(sum(row)==1 for row in rows_q)
assert all(sum(ans[i]*rows_q[i][j] for i in range(4))==ans[j] for j in range(4))
print('exactly row-stochastic, irreducible dyadic matrix:', matrix)
print('unique stationary solution verified in rational arithmetic:', list(map(float,ans)))
with tempfile.TemporaryDirectory() as name:
    path=Path(name)/'dyadic.json'; path.write_text(json.dumps(dict(matrix=matrix,groups=[0,0,1,1])))
    proc=subprocess.run([sys.executable,'-B','study.py','run','--input',str(path),'--lengths','3','--horizon','2','--test-episodes','4'],capture_output=True,text=True)
    print('study.py run exit:',proc.returncode)
    if proc.returncode==0:
        out=json.loads(proc.stdout)
        diag=out['stationary_diagnostics']
        print('reported stationary:',diag['stationary'],'positive groups:',diag['positive_groups'])
        print('maximum absolute stationary component error:',max(abs(float(x)-y) for x,y in zip(ans,diag['stationary'])))
    else:
        print(proc.stderr.strip())

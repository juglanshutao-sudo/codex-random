"""Run from the P03 freeze with python -B /path/to/probe.py."""
import itertools
import json
import subprocess
import sys
import tempfile
from pathlib import Path
import numpy as np
import scipy
from scipy.optimize import linprog

def solve(case):
    with tempfile.TemporaryDirectory() as work:
        path = Path(work)/"review.json"
        path.write_text(json.dumps(case))
        result = subprocess.run([sys.executable, "-B", "freight.py", str(path)], capture_output=True,text=True)
    print(case,"returncode",result.returncode)
    assert result.returncode==0, result.stderr
    r=json.loads(result.stdout)
    c=np.array(case["costs"])
    m,n=c.shape
    gain=linprog(c.ravel(),A_eq=np.vstack((np.kron(np.eye(m),np.ones(n)),np.tile(np.eye(n),(1,m)))),b_eq=case["supply"]+case["demand"],bounds=(0,None),method="highs")
    assert gain.success
    dual=r["dual"]
    assert np.all(np.add.outer(dual["row"],dual["col"])<=c)
    assert dual["value"]==r["optimum"]["cost"]==round(gain.fun)
    print("NW",r["northwest"],"OPT",r["optimum"],"HiGHS",gain.fun,"dual",dual,"gap",r["gap"],"profitable_rectangle_count",len(r["improving_rectangles"]))
    return r

print(sys.version,"SciPy",scipy.__version__)
matrix=[[0,1,1,0],[1,0,1,0],[1,1,0,0]]
case=dict(costs=matrix,supply=[2]*3,demand=[1,1,1,3])
r=solve(case)
assert r['gap']==2 and r['optimum']['cost']==0
# An independent NW construction as overlaps of ordered mass intervals.
scores=[]
for p in itertools.permutations(range(3)):
    for q in itertools.permutations(range(4)):
        edges=np.cumsum([0]+[case['demand'][j] for j in q])
        total=sum(max(0, min(2*k+2,edges[l+1])-max(2*k,edges[l]))*matrix[i][j] for k,i in enumerate(p) for l,j in enumerate(q))
        scores.append(total)
print('paper permutation range',len(scores),min(scores),max(scores))
assert len(scores)==144 and min(scores)>0
cyc=[[2 if i==j else 0 if j==(i+1)%4 else 5 for j in range(4)] for i in range(4)]
r=solve(dict(costs=cyc,supply=[1]*4,demand=[1]*4))
assert r['gap']==8 and r['improving_rectangles']==[]
zero=solve(dict(costs=[[-2,5],[4,-1]],supply=[0,0],demand=[0,0]))
assert zero['gap']==0 and zero['feasible_tables']==1
print("PASS")

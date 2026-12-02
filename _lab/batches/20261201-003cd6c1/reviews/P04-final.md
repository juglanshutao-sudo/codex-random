# P04 · final independent methods review

**Decision: approved in the stated scope.** Independent reviewer `/root/review_method`. Reviewed implementation revision `693fb910e3f45fe96449ce49b92bd67871d4537a`, batch 20261201-003cd6c1. The reviewer wrote only independent audit material. The runtime was Linux x86_64, CPython 3.12.14, NumPy 2.3.5, SciPy 1.17.0 and Matplotlib 3.10.8.

**V2 enumeration.** I encoded ordinary scheduling as a DAG of possible next jobs and enumerated every maximum-value path by the optimal suffix bound. This avoids the project's include/exclude recurrence and ordered prefix indices. I recomputed the best directed-lag repair of every proposal by all-pairs transitions and verified both extreme witnesses for each strict improvement. The 144 cases yield 276 optimal proposals in total, with all archived minima, maxima and counts matched. The witnesses obey the directed adjacency constraints and sum to their saved payouts.

**V3 measured improvement.** Eleven of 144 rows improve relative to their original exclude-on-tie proposal. At scale 3 the median regret falls from 18.6022% to 15.8234% in dense bookings and from 10.0144% to 9.6597% in sparse bookings. The bounded CLI distinguishes partial enumeration from exhaustion as confirmed by the project regression test. The count of optimal relaxed proposals may grow exponentially. The best repair over such proposals is a feasible heuristic and need not match the unrestricted exact optimum. The audit uses the project's seed generator to reconstruct the archived inputs.

## Reproduction and package checks

I ran `python -B -m unittest -q` in the project directory; 6 test groups passed. For the extended experiment the following commands reproduced the archived data byte for byte. The comparison exited 0 with empty output.

```sh
python -B tie_study.py --out /tmp/r003-method/ties
diff -rq evidence/ties /tmp/r003-method/ties
```

```text
strictly improved by trying ties: 11 of 144
dense scale 3 median regret (%) {'worst': 18.6022, 'standard': 18.6022, 'best': 15.8234}
sparse scale 3 median regret (%) {'worst': 12.0852, 'standard': 10.0144, 'best': 9.6597}
```

## Independent executable oracle

From the project directory save this script as `/tmp/check_final.py` and run `OPENBLAS_NUM_THREADS=1 python -B /tmp/check_final.py`. Expected outcomes are the archived metrics quoted above, witness consistency, and zero decision discrepancies within stated numerical precision.

```python
from pathlib import Path
from statistics import median
from csv import DictReader
from functools import cache
import json,sys
sys.path.insert(0,str(Path.cwd()))
from cases import random_case
def oracle(jobs,mat):
    seq=sorted(jobs,key=lambda q:(q.start,q.end,q.id))
    # DAG of potential *next* accepted jobs. No use of project tie-DP.
    @cache
    def suffix(i):
        after=[j for j in range(i+1,len(seq)) if i<0 or seq[i].end<=seq[j].start]
        best=max([seq[j].value+suffix(j)[0] for j in after],default=0)
        return best,[j for j in after if seq[j].value+suffix(j)[0]==best]
    def walk(i):
        if not suffix(i)[1]: yield []
        for j in suffix(i)[1]:
            for rest in walk(j): yield [seq[j]]+rest
    def evaluate(chain):
        dp=[]
        for i,q in enumerate(chain):
            dp.append(q.value+max((dp[j] for j,p in enumerate(chain[:i]) if p.end+mat[p.color][q.color]<=q.start),default=0))
        return max(dp,default=0)
    return {tuple(q.id for q in c):evaluate(c) for c in walk(-1)}
data=list(DictReader(Path('evidence/ties/tie_values.csv').open()))
witnesses={(r['density'],r['seed'],r['scale']):r for r in json.loads(Path('evidence/ties/improved_witnesses.json').read_text())}
imp=0; cases=0
for r in data:
    d=r['density']; s=int(r['seed']); k=int(r['scale'])
    jobs,mat=random_case(s,horizon=48 if d=='dense' else 144,scale=k)
    vals=oracle(jobs,mat)
    assert (len(vals),min(vals.values()),max(vals.values()))==tuple(int(r[c]) for c in ('count','worst','best'))
    cases+=len(vals)
    if max(vals.values())>int(r['standard']):
        imp+=1
        for key,want in [('observed_min',min),('observed_max',max)]:
            item=witnesses[d,s,k][key]
            seq=item['proposal']; path=item['repaired']; byid={j.id:j for j in jobs}
            assert vals[tuple(seq)]==item['value']==want(vals.values())
            assert all(p in seq for p in path) and len(path)==len(set(path))
            assert sum(byid[p].value for p in path)==item['value']
            assert all(byid[a].end+mat[byid[a].color][byid[b].color]<=byid[b].start for a,b in zip(path,path[1:]))
print('rows',len(data),'optima enumerated',cases,'improved',imp,'dual witnesses',len(witnesses)*2)
for d in ['dense','sparse']:
    g=[r for r in data if r['density']==d and r['scale']=='3']
    print(d, 'scale 3 median regret',*(round(median(100*(1-int(r[m])/int(r['exact'])) for r in g),4) for m in ('standard','best')))
```

Observed output, exit 0.

```text
rows 144 optima enumerated 276 improved 11 dual witnesses 22
dense scale 3 median regret 18.6022 15.8234
sparse scale 3 median regret 10.0144 9.6597
```

Reviewed file SHA-256.

```text
f50856b140b33f7a8ed7a3879370520fa4d0ae2718270cf3ae423fe7cef62859  tieaudit.py
96ca14c27cf3c87dcc28de9ba2f14fd37ee418e15da66725e97e8446f72d1220  tie_study.py
10dc6b37eb50cc68bc8c74c5eb90bf14a5042ea820dedf4f9e494405b77e47cf  evidence/ties/tie_values.csv
7419ccc98d03ebf80c3ee85967f019d637507d9ed9ce5130998edc6434945cad  evidence/ties/improved_witnesses.json
```

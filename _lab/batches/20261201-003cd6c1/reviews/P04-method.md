# Changeover · independent methods and implementation review

Reviewer `/root/review_method`, batch 20261201-003cd6c1. V1 Git commit `dcd6eac`, file hashes below. Read the registered design, solver, experiment, generators, README and archived paths. Reviewer did not edit the project.

**Independent objective and path audit.** I modeled each schedule as one unit of flow from a source to a sink on a directed acyclic compatibility graph. Entering a job vertex yields its job value. Directed edges encode precisely the adjacent accepted jobs' transition constraint, so any source–sink path is a feasible schedule. A unit-flow extreme point is integral by total unimodularity of the incidence matrix. Solving these LPs with HiGHS, independently from the project's per-color prefix DP and all-pairs oracle, matches all 144 unrestricted and 144 restricted optima. I independently recomputed the score, adjacent slacks, unique vertices and feasibility of all 576 stored paths. The generators supply inputs for this audit; the test does not import the project's scheduling routines. Sorting and setup cutoffs consider only predecessor jobs because durations are positive and setups nonnegative. Bridge jobs need not survive arbitrary subset deletion, a distinction respected by the DP.

**Actionable bias from ties.** The reference ordinary weighted-interval recurrence allows either solution when accept and skip tie. The published comparison uses skip. Changing only that convention to accept yields 60 different relaxed chains across 144 rows even though all relaxed objective values agree. Twenty-two repaired scores change. At dense scale 3, seed 6 changes from 156 to 136 against optimum 212; seed 18 changes from 143 to 165 against optimum 201. This materially changes a heuristic's reported losses on the identical optimization instances. A V2/V3 appendix could give per-instance differences, dual witnesses, and counts per unique booking collection, or find best/worst repairs over tied relaxed optima if the difference warrants it. This strengthens the interpretation of the Kleinberg–Tardos WIS comparator. It neither invalidates the archived, explicitly tie-broken primary comparison nor breaks exactness.

**Scope.** Registered optimization and path results pass this audit. Operation-count comparisons are analytical counts of unlike operations and do not establish measured speedups. LP verification uses small integral weights from the archived cohort, and the secondary tie experiment compares two deterministic tie choices, not all possible relaxed optima.

## Audited bytes

Project-local inputs and implementation. Linux x86_64, CPython 3.12.14, NumPy 2.3.5, SciPy 1.17.0.

```text
a42c90961bbcd128c7d6b7d8dae36536ce82e5e847a21268503952e511cf77c1  schedule.py
0d36b1a5edf3b98b10382a1828add839ee71195f74df786d6483743c6cd091aa  cases.py
33454f1468754c0faa925ba2f0b3ef986b68c8a4bb3cdf6ab20eddc99473299c  study.py
325af02dc792b1e80403b783a2159be39af53b9aebe08857a84be9665a27dcf5  oracles.py
2f6cde2987c581ef2fa84de869925e899c3751bfa90aeff853c567a4a88fce87  evidence/design.md
8d6761a48f4c607fd855702c22bf268ba57b9075de2d7b29d89f57af0220682e  README.md
71c4e287f9471cbdd235a466b742d9c6bdc4983196dceb39c3dca23a83042492  evidence/results/paired.csv
052e406dc72d0cbd3648aa451aa97bb3413da3f132dbdb3554114fcd16da79d3  evidence/results/paths.jsonl
a037dfa1e1557b8400887a51888cc9e8aaa721685c142bc587dd5214a6e72461  evidence/results/summary.csv
```

## Independent check

From the project directory save the following block as `/tmp/check.py` and run `OPENBLAS_NUM_THREADS=1 python -B /tmp/check.py`. This reviewer generated this check independently of the author. The code block is included so the audit survives cleanup of temporary files.

```python
from pathlib import Path
import sys, json
import numpy as np
from scipy.optimize import linprog
from scipy.sparse import coo_matrix
sys.path.insert(0,str(Path.cwd()))
from cases import random_case

def network(jobs,mat):
    # One unit of flow from source through each accepted job vertex to the sink.
    n=len(jobs); src=n; sink=n+1
    arcs=[(src,sink,0)]+[(src,i,j.value) for i,j in enumerate(jobs)]+[(i,sink,0) for i in range(n)]
    arcs.extend((i,k,q.value) for i,p in enumerate(jobs) for k,q in enumerate(jobs)
                if p.end+mat[p.color][q.color]<=q.start)
    a,b,v=map(np.array,zip(*arcs)); ix=np.arange(len(arcs))
    inc=coo_matrix((np.r_[np.ones(len(arcs)),-np.ones(len(arcs))],(np.r_[a,b],np.r_[ix,ix])),shape=(n+2,len(arcs))).tocsr()
    supplies=np.zeros(n+2); supplies[src]=1; supplies[sink]=-1
    lp=linprog(-v,A_eq=inc,b_eq=supplies,bounds=(0,None),method='highs')
    assert lp.success
    return round(-lp.fun)
def relaxed(jobs):
    # Resolve ties in favor of the current (latest-ending) job. Different legal optimal solution.
    seq=sorted(jobs,key=lambda j:(j.end,j.start,j.id))
    dp=[(0,[])]
    for i,q in enumerate(seq):
        pos=sum(p.end<=q.start for p in seq[:i])
        v,path=dp[pos]
        dp.append((v+q.value,path+[q]) if v+q.value>=dp[-1][0] else dp[-1])
    return dp[-1]
errs=[]; diffs=[]; nways=0; pathcount=0
for row in map(json.loads,Path('evidence/results/paths.jsonl').read_text().splitlines()):
    jobs,m=random_case(row['seed'],horizon=48 if row['density']=='dense' else 144,scale=row['scale'])
    by_id={j.id:j for j in jobs}
    opts=row['schedules']
    exact=network(jobs,m)
    repair=network([by_id[i] for i in row['relaxed_path']],m)
    for key,v in [('exact',exact),('repair',repair)]: errs.append(abs(v-opts[key]['value']))
    for key,x in opts.items():
        path=[by_id[i] for i in x['path']]
        assert len(set(path))==len(path) and sum(j.value for j in path)==x['value']
        assert [b.start-a.end-m[a.color][b.color] for a,b in zip(path,path[1:])]==x['transition_slack']
        assert all(z>=0 for z in x['transition_slack'])
        pathcount+=1
    w,p=relaxed(jobs)
    assert w==row['relaxed_upper_bound']
    if [q.id for q in p]!=row['relaxed_path']:
        nways+=1
        alt=network(p,m)
        if alt!=repair: diffs.append((alt-repair,row['density'],row['scale'],row['seed'],repair,alt,exact))
print('network LP scores',len(errs),'maximum discrepancy',max(errs),'path certificates',pathcount)
print('alternative tied relaxed chains',nways,'changed repaired scores',len(diffs))
print('smallest and largest change (delta,density,scale,seed,published,alternative,exact)',min(diffs),max(diffs))
```

Observed standard output, exit 0.

```text
network LP scores 288 maximum discrepancy 0 path certificates 576
alternative tied relaxed chains 60 changed repaired scores 22
smallest and largest change (delta,density,scale,seed,published,alternative,exact) (-20, 'dense', 3, 6, 156, 136, 212) (22, 'dense', 3, 18, 143, 165, 201)
```

# P01 independent research review

Reviewer `/root/ref_literature` (independent of authorship). Frozen V1 commit `ff11a0e3f2c51e5468513217d1b1058bab969dbf`. Debian 13, CPython 3.12.14, Git 2.56.1. Run in the frozen anchor-diff directory with `python -B`.

**Verdict.** The registered computational claim passes on its specified cohort. The contribution is an instrument and controlled case study. Git's pinned source explicitly describes recursive local uniqueness, range extension and a Myers fallback. The project's one global uniqueness pass plus Hirschberg has a different fallback and recursion rule. SequenceMatcher is a real independently implemented comparator. A direct citation to Hirschberg would credit the exact solver. [Git v2.48.0 source inspected](https://raw.githubusercontent.com/git/git/v2.48.0/xdiff/xpatience.c) · [Hirschberg, 1975](https://doi.org/10.1145/360825.360861)

**Independent check.** I computed edit optima for all 97 ordered input pairs with a separate forward, one-row LCS recurrence. Each matched the committed full edit count. I also extended the crossing counterexample to lengths 2, 9 and 31. Anchor edit counts were 4, 18 and 62, while full and SequenceMatcher each used 2 throughout. The ratio can grow without bound by construction.

~~~python
import csv
from experiment import cases
from anchor_diff import compare
def optimum(a,b):
    prev=[0]*(len(b)+1)
    for x in a:
        cur=[0]
        for j,y in enumerate(b):
            cur.append(prev[j]+1 if x==y else max(cur[-1],prev[j+1]))
        prev=cur
    return len(a)+len(b)-2*prev[-1]
rows=list(csv.DictReader(open('evidence/v1.csv')))
assert len(rows)==97
assert all(optimum(a,b)==int(r['full_edits'])
           for r,(_,_,_,a,b) in zip(rows,cases()))
for n in (2,9,31):
    print([v['edits'] for v in compare(['x']+['a']*n,['a']*n+['x'])['methods'].values()])
for n in (64,240):
    print(len({tuple(a) for f,nn,s,a,b in cases() if f=='local' and nn==n}))
~~~

**Impact and remaining gap.** The last command returns 1 for each size. The 24 target revisions have only two distinct source texts, and every fifth line is boilerplate at the same positions. Seeds vary the edit locations. The experiment is falsifiable through its work and edit ceilings, but cannot estimate how often similar savings occur on independent documents. Work counts measure DP visits and exclude hashing, LIS and replay. For a deeper study, independently vary duplicate spacing and source texts, and report paired work and edit inflation on held-out transitions.

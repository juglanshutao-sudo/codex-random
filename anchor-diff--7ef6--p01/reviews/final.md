# P01 · Final independent research acceptance

Reviewer `/root/ref_method`, 2026-12-02 UTC. Linux x86_64, CPython 3.12.14. Release under review `18465a20d6c38eed9e7b9ea2892bb4acf0b37cb4`, including V2 corrections and V3 supplemental evidence. Prior reports consulted in this project were `reviews/v1-literature.md`, `reviews/v1-method.md` and `reviews/v1-counter.md`.

**Acceptance.** Accept the registered edit-quality and DP-work claims and the descriptive follow-up. The public verifier passed six tests, including reconstruction of 3,969 exact-small comparisons. An independent row-DP recurrence agreed with all 69 follow-up optima. All four before/after files matched the corresponding V1 and release Python sources byte for byte. Both actual revisions reached the optimum in all three methods (37 edits for bearings and five for ledger).

**Review dispositions.** The literature review identified just two source texts in the original 24 primary runs. The README now discloses this denominator. I counted twelve distinct generated source documents within each of the five new density conditions. The method review's crossing marker cost remains 512 versus two edits and the counterexample review's SequenceMatcher failure remains four versus two. The new 25% named-line group had two nonoptimal anchor runs in twelve, with up to 26 extra edits. The optional primary Hirschberg source is identified in the literature review. Wall-time comparisons and general revision-history representativeness remain open, correctly outside the claims.

**Commands run.** From the frozen release project directory, run `PYTHONDONTWRITEBYTECODE=1 python verify.py`. The independent acceptance check follows.

```sh
python -B - <<'PY'
import csv,pathlib,hashlib,subprocess
from postreview import corpus
from collections import defaultdict
from anchor_diff import compare
d=defaultdict(set)
for (fam,key,a,b),row in zip(corpus(),csv.DictReader(open('evidence/v3.csv')),strict=True):
    s=[0]*(len(b)+1)
    for token in a:
        t=[0]
        for j,v in enumerate(b):
            t.append(s[j]+1 if token==v else max(t[-1],s[j+1]))
        s=t
    assert len(a)+len(b)-2*s[-1]==int(row['optimal_edits'])
    d[fam].add(tuple(a))
    if fam=='real-revision':
        print(key,[row[m] for m in ('anchor_edits','optimal_edits','sequence_edits')])
print('distinct source counts',[(k,len(v)) for k,v in d.items()])
print('crossing', [r['edits'] for r in compare(['x']+['r']*256,['r']*256+['x'])['methods'].values()])
print('sequence case',[r['edits'] for r in compare(list('aaaa'),list('abaa'))['methods'].values()])
root=pathlib.Path.cwd().parent
for name,directory in [('ledger','bracket-ledger--7ef6--p04'),('bearings','compass-resultant--7ef6--p03')]:
    for which in ('before','after'):
        f=pathlib.Path('examples/revisions')/(name+'.'+which+'.txt')
        g=(root if which=='after' else root.parent/'v1')/directory/(name+'.py')
        print(f,g.name,f.read_bytes()==g.read_bytes())
PY
```

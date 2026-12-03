# P01 Foldover Bench — independent method review B, V1

2026-12-02 UTC · Reviewer /root/review_b · Method, baselines, raw artifacts and edge inputs · Batch 20261202-f3af00c7/create_batch

Frozen commit `7695ce8a74004e1910cb1d84980c95a15f490c79`. I extracted this project alone using `python /tmp/f3-freeze.py 7695ce8a P01` and ran the following checks inside that snapshot.

**Disposition.** The registered algebraic and finite-sample teaching comparisons pass. Repair the ordinary command-line input preservation defect before release.

**Execution.** From the extracted tree I ran `python -B -m unittest -q` (6 passed), `python -B study.py --out reviewer_result`, and `python -B foldover.py examples/screen.json -o reviewer_spec.json`. Comparing the report to results/demo.json and each of the three study CSV files to its checked-in counterpart returned exit 0. The raw, summary, and integer-oracle files contain 2,976, 48, and 35 data rows. Independently grouping the raw estimates by scene, noise and strategy recovered each reported RMSE to 1e-12. The raw CSV SHA-256 was `1d92320f965f67191026efe80dccad24b976f963c3bdbb720ef697d71632345f`.

**Structural check.** On 76 custom matrices, including chained negative generators, every zero/partial/full append choice I tried matched an independent NumPy SVD rank calculation. I dropped each column in turn to characterize individually estimable coordinates. The screen design has rank 8 before and 13 after, despite the continued BD/CE ambiguity. The blind strategy averages over the possible named factors at equal weight. Those records reuse 32 paired seed streams. The sample RMSE difference between blind and targeted R4 estimates consequently has no interpretation as a difference based on independent replicated cohorts. Documentation adequately describes the pairing. The NIST mirror/alternative-foldover examples are appropriate structural comparators within the specified two-factor model.

**Reproducible input loss.** Copy examples/screen.json to /tmp/screen-copy.json and run `python -B foldover.py /tmp/screen-copy.json -o /tmp/screen-copy.json`. It exits 0, replacing the user's original configuration with the report. A subsequent `python -B foldover.py /tmp/screen-copy.json` exits 2 with `foldover: 'free'`. Guard identical input/output files before writing, including equivalent paths or existing hard links, and test that the original bytes survive. Published simulations are unaffected.

## Independent check source

After the main workflow above, run this source from the project root with `PYTHONPATH=. python -B`.

```python
import csv, json, itertools, math, statistics
from pathlib import Path
import numpy as np
import bench as b
raw=list(csv.DictReader(open('reviewer_result/raw.csv')))
summary=list(csv.DictReader(open('reviewer_result/summary.csv')))
for summary_row in summary:
    group=[r for r in raw if all(r[k]==summary_row[k] for k in ('scene','noise_sd','method'))]
    assert all(abs(float(r['estimate'])-float(r['truth'])-float(r['error']))<1e-13 for r in group)
    assert abs(math.sqrt(statistics.mean(float(r['error'])**2 for r in group))-float(summary_row['rmse']))<1e-12
print('raw RMSE + stored errors',len(raw),len(summary))
n=0
for free,gens in [('AB',{'C':'-A','D':'BC'}),('CBA',{'F':'-AB','E':'AC'}),('BAC',{'D':'ABC'})]:
    fs,rows,terms=b.design(dict(free=free,generators=gens))
    for flip in ('',*fs,''.join(fs)):
        for count in (0,1,len(rows)//2,len(rows)):
            a=b.augment(rows,flip,count); x=np.array([[1 if t=='1' else math.prod(row[f] for f in t) for t in terms] for row in a])
            rank=np.linalg.matrix_rank(x)
            expected=[t for j,t in enumerate(terms) if np.linalg.matrix_rank(np.delete(x,j,axis=1))<rank]
            obs=b.analyze(a,terms)
            assert (rank,expected)==(obs['rank'],obs['estimable'])
            n+=1
print('numpy rank/drop-column checks',n)
case=dict(free='BA',generators={},effects={'A':1},target='A',flip='A',append=2)
out=b.experiment(case)
print('nonalphabetic free base rows',[(r['A'],r['B']) for r in out['run_sheet'][:4]])
```

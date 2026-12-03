# P01 Foldover Bench — final independent method review B

2026-12-03 UTC · Reviewer /root/review_b · Method, baselines, raw data and edge inputs · Batch 20261202-f3af00c7/create_batch

Frozen commit `c381cbe031ff7be922a52cc5c35f2910707b4caf`. I extracted a new isolated project tree with `python /tmp/f3-freeze.py c381cbe0 P01` and ran the workflows below there.

**Pass.** V1 input loss is closed. The simulator and measured-sheet CLIs each reject an output that names the input directly, via a symlink, or via a hard link. I compared input bytes before and after all six failures. Each invocation exited 2, and the new atomic write path preserved the input.

**Reproduction.** I ran `python -B -m unittest -q` (12 passed), `python -B study.py --out reviewer_result`, and `python -B followup.py --out reviewer_follow`. A recursive comparison of the follow-up directory to results/followup returned 0. Running the [V1 review oracle](B-v1.md) again recovered all 48 RMSE summaries from 2,976 records and matched 76 independent rank/delete-column SVD checks.

**New attribution evidence.** I reopened all five CSV sheets plus their stage JSON reports. For each of 15 stages I formed the intercept, main-effect, and two-factor columns, checked numerical rank, deleted each focus column for estimability and independently fitted least squares. Each null and each numeric coefficient in the three-term focus matched within 1e-11. At 24 runs, successive A and B flips support A=0, BD=2, CE=−0.5, while repeating A twice leaves BD and CE unresolved. At 16 runs, the mixed-prefix design identifies all three focus terms at rank 14 and the mixed-parity design identifies BD only at rank 15. Higher global rank thus need not identify the desired term. The input-only workflow removes knowledge of the simulation coefficients from estimation.

**Scope.** The budget study, NIST example and follow-up are demonstrations under a second-order linear model. Physical attribution may change under drift or aliased higher-order terms. This review found no remaining material method or input-preservation issue within the declared scope.

## Additional independent check source

Run from the extracted project root after creating the indicated reviewer outputs.

```python
import itertools,subprocess,json,csv,os,tempfile,sys
from pathlib import Path
import numpy as np
for source,cli,extra in [('examples/screen.json','foldover.py',[]),('reviewer_follow/separate.csv','attribution.py',['--focus','A,BD,CE'])]:
 with tempfile.TemporaryDirectory() as d:
    p=Path(d)/'input';content=Path(source).read_bytes();p.write_bytes(content)
    for name in ('same','hard','symlink'):
        dst=Path(d)/name
        if name=='same':dst=p
        elif name=='hard':os.link(p,dst)
        else:dst.symlink_to(p)
        proc=subprocess.run([sys.executable,'-B',cli,p,*extra,'-o',dst],capture_output=True)
        assert proc.returncode==2 and p.read_bytes()==content
 print('preserved input on same, hardlink, symlink:',cli)
stages=0
for name in ('repeat_A','repeat_twice','separate','mixed_prefix','mixed_parity'):
 rows=list(csv.DictReader(open('reviewer_follow/'+name+'.csv')))
 out=json.load(open('reviewer_follow/'+name+'.json'))
 fs=out['factors'];terms=['1',*fs,*map(''.join,itertools.combinations(fs,2))]
 for stage in out['stages']:
    select=rows[:stage['total_runs']];x=np.array([[1 if t=='1' else np.prod([int(r[c]) for c in t]) for t in terms] for r in select])
    y=[float(row['y']) for row in select];rank=np.linalg.matrix_rank(x)
    assert rank==stage['rank']
    fit=np.linalg.lstsq(x,y,rcond=None)[0]
    for t in out['focus']:
        j=terms.index(t);ident=rank>np.linalg.matrix_rank(np.delete(x,j,axis=1));obs=stage['cumulative_ols'][t]
        assert (obs is not None)==ident and (obs is None or abs(obs-fit[j])<1e-11)
    stages+=1
print('stage checks',stages)
```

# P01 independent reproduction · V1

2026-12-02 UTC · reviewer C, agent `/root/review_c` · create_batch `20261202-f3af00c7` · immutable commit `7695ce8a74004e1910cb1d84980c95a15f490c79`.

I extracted the project with `python /tmp/f3-freeze.py 7695ce8a P01` and worked in that archive. The following commands run there with fresh output paths.

**Verdict.** The fixed research contrasts and identifiability results pass independent reproduction. The CLI fails the input-preservation check below. Repair and recheck it before release.

I read the frozen preregistration, design, response, RREF and study code. NIST's mirror and single-factor augmentations are distinct controls here. The model includes every pair and an intercept, so isolating A does not independently identify BD and CE. An independent ±1 design generator, numerical SVD column-deletion check, seeded response reconstruction and direct dot product reproduced every one of the 2,976 estimates and target-rank flags to 1e−12. Independent aggregation reproduced all 48 bias and RMSE cells. The shipping test suite passed 6/6. All three study CSVs reproduced byte for byte.

```sh
python -B -m unittest -q
python -B study.py --out /tmp/f3c1-reproduced
for f in raw.csv summary.csv oracle.csv; do cmp "results/$f" "/tmp/f3c1-reproduced/$f"; done
python -B foldover.py examples/partial.json
```

The partial example has rank 10, inner product AB/CD = −3/5, and estimable OLS values AB = 0.5 and CD = 1.5. Partial correlation can coexist with individual estimability. The null scene at zero noise has a correct A contrast with rank-deficient replication. The results concern the fixed two-factor working model, input specifications and Gaussian error model.

**Input loss.** In a temporary directory I copied `examples/screen.json` to `config.json` and ran `python -B foldover.py config.json -o config.json`. Exit 0 replaced the user's configuration with a nested report. Running `python -B foldover.py config.json` then returned 2. Reject aliasing input/output paths, including equivalent paths to the same existing file, before opening the destination. The study's fresh-output recommendation is sufficient for reproducing its published values.

## Independently executed oracle

Run this Python program from the extracted project directory after the commands above. The outputs named in this listing are temporary reviewer outputs.

```python
import csv, itertools, math, random, json, subprocess
from collections import defaultdict
from pathlib import Path
import numpy as np
R=Path('/tmp/f3c1-reproduced')
def rows(file):return list(csv.DictReader((R/file).open()))
def model(scene,flip):
    fields='ABCD' if scene=='R4' else 'ABCDE'
    terms=['1',*fields,*map(''.join,itertools.combinations(fields,2))]
    base=[]
    for a,b,c in itertools.product([-1,1],repeat=3):
        d=a*b*c if scene=='R4' else (-1 if scene=='R3-sign' else 1)*a*b
        base.append((a,b,c,d) if scene=='R4' else (a,b,c,d,a*c))
    aug=base+[tuple(-z if f in flip else z for f,z in zip(fields,v)) for v in base]
    return terms,np.array([[1 if t=='1' else math.prod(v[fields.index(f)] for f in t) for t in terms] for v in aug])
errs=defaultdict(list)
for r in rows('raw.csv'):
    sc,flip=r['scene'],r['flip']
    ts,x=model(sc,flip)
    j=ts.index(r['target'])
    rank=np.linalg.matrix_rank(x)
    assert rank==int(r['rank'])
    assert (rank>np.linalg.matrix_rank(np.delete(x,j,axis=1)))==bool(int(r['estimable']))
    beta=dict(R3={'BD':2,'CE':-.5},R4={'AB':.5,'CD':1.5},null={},**{'R3-sign':{'A':1,'BD':2,'CE':-.5}})[sc]
    rng=random.Random(int(r['seed']))
    y=x@np.array([5 if t=='1' else beta.get(t,0) for t in ts])+np.array([rng.gauss(0,1)*int(r['noise_sd']) for _ in x])
    val=np.dot(x[:,j],y)/16
    assert abs(val-float(r['estimate']))<1e-12
    errs[sc,r['noise_sd'],r['method']].append(val-beta.get(ts[j],0))
for r in rows('summary.csv'):
    e=errs[r['scene'],r['noise_sd'],r['method']]
    assert abs(np.mean(e)-float(r['bias']))<1e-12 and abs(np.mean(np.square(e))**.5-float(r['rmse']))<1e-12
print('all 2976 estimates, ranks, identifiability flags and 48 RMSE/bias cells matched')
cmd=['python','-B','foldover.py','examples/partial.json']
s=json.loads(subprocess.check_output(cmd))
print('partial',s['after']['rank'],[v for v in s['after']['partial_inner_products'] if v[:2]==['AB','CD']],s['after']['estimable_ols'])
```

# P04 · Independent reproduction and counterexamples

Reviewer /root/p05, no P04 implementation role. Frozen 8f48120, files copied from the Git blobs into a clean temporary directory. CPython 3.12.14, NumPy 2.3.5 on Linux x86-64. I inspected PROTOCOL.md, chord.py and check.py, then ran `python3 -B check.py` and `python3 -B chord.py <new-dir>`. All 69 shape checks passed; the three regenerated files were byte-identical to evidence/v1.

**Independent scorer.** Re-evaluated every archived knot and reference curve using repeated linear interpolation in two real coordinates and unit-direction segment projections. Across all 414 rows, maximum absolute discrepancy in normalized sampled distance at 2,049 points was 2.52×10⁻¹⁶. At 16,385 samples the largest change from the archive was 9.41×10⁻⁶. The K=8 paired median was 1.0, with 25 strict wins and one strict loss at both resolutions. These numbers refute H1 on the named grid. A finer grid does not certify a bound on continuous geometric error.

**Issue and retest.** The archived summary's worst_curve at K4 (random-28) and K16 (random-15) selected numerical ties, with absolute excess only 1.25×10⁻¹⁶ and 7.31×10⁻¹⁷, below its 10⁻¹² threshold. I reported this to /root/p04. Owner corrected chord.py SHA-256 `1a4b45385e44615be7f2256c5de4723cd3bf3421a8d1c1182c40de768a36f48c`. I reran it to a new directory and diffed all files against evidence/final. K4 now reports 9/55/0 wins/ties/losses, K8 25/38/1 (random-33 loses), K16 35/29/0. Both budgets with zero losses now report a null largest-loss curve. The corrected finding is closed. Independent reproduction passed.
<details><summary>Independent checker (save locally and pass the frozen project directory)</summary>

```python
import csv, json, statistics, sys
from pathlib import Path
import numpy as np
root=Path(sys.argv[1])/"evidence/v1"
data=json.loads((root/"curves.json").read_text())
rows=list(csv.DictReader((root/"trials.csv").open()))
def eval_casteljau(controls,t):
    t=np.asarray(t).reshape(-1,1,1)
    pts=np.expand_dims(controls,0)
    for _ in range(3):
        pts=(1-t)*pts[:,:-1,:]+t*pts[:,1:,:]
    return pts[:,0,:]
def measure(source, vertices):
    best=np.full(len(source),np.inf)
    for a,b in zip(vertices,vertices[1:]):
        u=b-a
        size=np.hypot(*u)
        unit=u/size if size else np.zeros(2)
        rel=source-a
        pos=np.clip(rel[:,0]*unit[0]+rel[:,1]*unit[1],0,size)
        diff=rel-pos[:,None]*unit
        best=np.minimum(best,np.hypot(diff[:,0],diff[:,1]))
    return max(best)
for samples in (2049,16385):
    vals={}
    delta=0
    for r in rows:
        coords=np.array(data[r['curve']]); size=np.hypot(*np.ptp(coords,axis=0))
        source=eval_casteljau(coords,np.linspace(0,1,samples))
        verts=eval_casteljau(coords,json.loads(r['knots']))
        e=measure(source,verts)/size if size else 0
        delta=max(delta,abs(e-float(r['max_distance_normalized'])))
        if r['curve'].startswith('random') and r['segments']=='8':
            vals.setdefault(r['curve'],{})[r['method']]=e
    ratios=[d['adaptive']/d['uniform'] for d in vals.values()]
    print(samples, 'rows',len(rows),'max absolute discrepancy vs archive',delta,'median',statistics.median(ratios),
          'strict wins',sum(d['uniform']-d['adaptive']>1e-12 for d in vals.values()),
          'strict losses',sum(d['adaptive']-d['uniform']>1e-12 for d in vals.values()))
```

</details>

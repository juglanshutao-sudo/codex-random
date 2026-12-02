# Quadrat Richness — independent final scientific review

**Verdict: PASS within the scope below.** Project `20261201-b50fa832-P06`. Reviewer task `/root/science_release`. Frozen V3 source commit `5063aac6d34e4b4a91d3e99518f662636e14ad9d`. I reviewed the initial [method](method.md), [reproduction](reproduction.md) and [sources](sources.md) reports, and ran the checks below against `/workspace/scratch/review/5063aac6d34e4b4a91d3e99518f662636e14ad9d/quadrat-richness--b50fa832--p06` using CPython 3.12.14.

The 14-test suite passed. Fresh generation reproduced the full 16,128-row raw survey archive byte for byte. Reanalysis returned 1,344 map contrasts. The pooled equal-plot gain difference was 18.859848 species, with bootstrap endpoints 18.420729 and 19.281532. The primary table and the entire exploratory effort decision table were byte-identical to the archive.

**Closed, medium (reproduction review).** From the full archive I deleted all eight nearest and stratified replicates for map 0 in the toroidal, patch-3, heavy-margin, 16-plot cell, leaving uniform observations. The CLI reported 16,120 of 16,128 records, exited 2 and created no inference directory. Deleting the entire map in this cell likewise rejected 16,116 rows. The method and sources reviews had no outstanding findings.

**V3 prospective selection.** At budget 32 I independently enumerated training options using rational costs and errors on even map IDs only. With free travel the winner was 16 stratified plots with Chao2, with held-out MAE 15.859244. At unit travel cost the winner was four nearest plots with first-order jackknife, with held-out MAE 41.480469. Each held-out value used 64 survey replicates on 16 odd maps. Replacing all held-out routes and errors with unrelated values preserved both training decisions and training costs. The budget constrains mean training cost. These options and simulated landscapes delimit the exploratory comparison. The preregistered comparison fixes plot count.

## Reproduction commands

From the named source directory, set `out` to an empty writable scratch directory. The generation commands and comparisons below all exited zero.

```sh
python -B -m unittest -q
python -B experiment.py --output "$out/surveys.csv.gz"
cmp evidence/surveys.csv.gz "$out/surveys.csv.gz"
python -B analyze.py --raw "$out/surveys.csv.gz" --out "$out"
cmp evidence/primary.csv "$out/primary.csv"
python -B effort.py > "$out/effort-frontier.csv"
cmp evidence/effort-frontier.csv "$out/effort-frontier.csv"
```

## Independent probe

Save the following as `/tmp/p06-release-probe.py` and run `PYTHONPATH=. python -B /tmp/p06-release-probe.py` in the same source directory. The probe exited zero. Its assertions and inputs specify the additional acceptance checks.

```python
import csv, gzip, subprocess, sys
from statistics import mean
from fractions import Fraction as F
from pathlib import Path
from tempfile import TemporaryDirectory
from effort import select_policy
with gzip.open('evidence/surveys.csv.gz','rt') as f:
    rows=list(csv.DictReader(f))
regime = [r for r in rows if (r['boundary'],r['pattern'],r['margin'])==('torus','patch3','heavy')]
with TemporaryDirectory() as d:
    for typ,omit in [('pair', {'nearest','stratified'}), ('whole', {'nearest','stratified','uniform'})]:
        kept = [r for r in rows if not (r['boundary']=='torus' and r['pattern']=='patch3' and r['margin']=='heavy' and
                    r['plots']=='16' and r['map_id']=='0' and r['design'] in omit)]
        path=Path(d)/(typ+'.gz'); out=Path(d)/('out-'+typ)
        with gzip.open(path,'wt') as f:
            w=csv.DictWriter(f,fieldnames=rows[0]); w.writeheader(); w.writerows(kept)
        proc=subprocess.run([sys.executable,'-B','analyze.py','--raw',path,'--out',out],capture_output=True,text=True)
        assert proc.returncode==2 and not out.exists()
        print(typ, proc.stderr.strip(), 'exit',proc.returncode)
for weight in (0,1):
    trains=[r for r in regime if int(r['map_id'])%2==0]
    held=[r for r in regime if int(r['map_id'])%2==1]
    assert len(set(r['map_id'] for r in trains)&set(r['map_id'] for r in held))==0
    options=[]
    for design in ('nearest','stratified','uniform'):
        for plots in (4,16,64):
            pool=[r for r in trains if r['design']==design and int(r['plots'])==plots]
            cost=mean(plots+weight*F(r['route']) for r in pool)
            if cost<=32:
                options.extend((mean(F(r[e+'_ae']) for r in pool),cost,(design,plots,e)) for e in ('observed','chao2','jack1'))
    design,plots,e=min(options)[2]
    test=[r for r in held if r['design']==design and int(r['plots'])==plots]
    target=float(mean(F(r[e+'_ae']) for r in test))
    chosen=select_policy(regime,32,weight,'all')
    assert (chosen['policy'],chosen['plots'],chosen['estimator'])==(design,plots,e)
    assert abs(chosen['held_mae']-target)<1e-12
    poisoned=[dict(r, route='100000',observed_ae='123',chao2_ae='456',jack1_ae='789') for r in held]
    retest=select_policy(trains+poisoned,32,weight,'all')
    assert all(retest[k]==chosen[k] for k in ('policy','plots','estimator','train_mean_cost'))
    print("weight",weight,"choice",design,plots,e,"held",len(test),"MAE",target,"poisoned held selection unchanged")
```

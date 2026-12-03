"""Independent keyed V3/V4 comparison and Gaussian paired-interval calculation."""
import csv
import json
from pathlib import Path
import sys
import numpy as np
from scipy.stats import t

oldpath, newpath, rawpath = map(Path, sys.argv[1:])
for name, keynames, expected in (
    ('grid_cost.csv', ('law','spectrum','p','n','cost'), (168,24,24)),
    ('pair_cost.csv', ('law','spectrum','p','n','cost','a','b','subset'), (3360,480,344)),
):
    def load(path):
        with (path/name).open() as f:
            rows=list(csv.DictReader(f))
        out={tuple(r[k] for k in keynames):r for r in rows}
        assert len(out)==len(rows)
        return out
    v3,v4=load(oldpath),load(newpath)
    assert v3.keys()==v4.keys()
    matrix_total=cleared=gaussian=previously_blank=0
    for key,a in v3.items():
        b=v4[key]
        assert a.keys()==b.keys()
        assert all(a[k]==b[k] for k in a.keys()-{'mean_low','mean_high'})
        old=a['mean_low'],a['mean_high']
        new=b['mean_low'],b['mean_high']
        assert bool(old[0])==bool(old[1])
        if a['law']=='t6' and a['cost'].split('_',1)[0]=='matrix':
            matrix_total+=1
            assert new==('','')
            cleared+=old!=new
            previously_blank+=old==('','')
        else:
            assert old==new
            gaussian+=a['law']=='gaussian'
    assert (len(v4),matrix_total,cleared)==expected
    print(name,'(rows, t6 matrix empty, formerly present, previously empty, Gaussian rows unchanged)',
          len(v4),matrix_total,cleared,previously_blank,gaussian)
    if name=='pair_cost.csv':
        pair_table=v4
with np.load(oldpath/'grid_cost.npz') as a, np.load(newpath/'grid_cost.npz') as b:
    assert set(a)==set(b)
    for k in a:
        np.testing.assert_array_equal(a[k],b[k])
        print('exact V3/V4:',k,a[k].shape)
manifest=json.loads((rawpath/'manifest.json').read_text())
i=next(i for i,cell in enumerate(manifest['cells']) if (cell['law'],cell['spectrum'],cell['p'],cell['n'])==('gaussian','spike',16,21))
ix=[manifest['methods'].index(k) for k in ['OAS','CV']]
with np.load(rawpath/'raw.npz') as data:
    matrix=[data['fro'][i,:,j] for j in ix]
    score=[data['score'][i,:,j] for j in ix]
dm=matrix[0]-matrix[1]
ds=score[0]-score[1]
flip=(dm*ds<0)&~np.isclose(*matrix,rtol=1e-10,atol=1e-12)&~np.isclose(*score,rtol=1e-10,atol=1e-12)
assert flip.sum()==71
for cost,margin in [('matrix_at_score_winner',dm),('score_at_matrix_winner',ds)]:
    for subset in ('flips_only','all_resolved'):
        vals=abs(margin[flip]) if subset=='flips_only' else np.where(flip,abs(margin),0)
        row=pair_table[('gaussian','spike','16','21',cost,'OAS','CV',subset)]
        m=np.mean(vals)
        half=t.ppf(.975,len(vals)-1)*np.std(vals,ddof=1)/np.sqrt(len(vals))
        result=[m,m-half,m+half]
        np.testing.assert_allclose(result,[float(row[k]) for k in ('mean','mean_low','mean_high')],rtol=1e-13,atol=1e-15)
        print('Gaussian p16 n21',cost,subset,len(vals),'mean and 95% CI',result)

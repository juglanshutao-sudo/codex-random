# P01 · Final independent reproduction

2026-12-03 UTC · agent `/root/review_c`, original reviewer C · batch `20261202-f3af00c7` · frozen Git commit `c381cbe031ff7be922a52cc5c35f2910707b4caf`.

I ran `python /tmp/f3-freeze.py c381cbe031ff7be922a52cc5c35f2910707b4caf P01` and worked in the extracted archive.

**PASS.** Both CLIs now refuse input/output aliasing. For each I copied its input into a temporary directory, tried the identical path, a symbolic link, and a hard link. All six attempts returned 2 and preserved the original bytes. Separate output succeeded immediately afterward. This closes my V1 blocking issue.

12 tests passed. The three registered CSVs, the seven-factor example report and the full follow-up directory reproduced byte for byte. My independent ±1 generator, SVD deletion ranks and response calculation reproduced all 2,976 estimates, rank/estimability flags and 48 RMSE/bias cells. The partial example again gives rank 10, AB/CD inner product −3/5, AB=0.5 and CD=1.5.

The added attribution workflow supports the original educational goal. Independent SVD and least-squares on response CSVs matched all 15 stages and all 45 target checks. The 16-run mixed-prefix rank-14 design identifies (A,BD,CE)=(0,2,−0.5). The alternative rank-15 design at the same budget identifies only BD=2. The 24-run A-then-B design reaches rank 16 and identifies all three. The experiment covers these selected layouts and the two-factor working model. It does not establish a causal attribution under higher-order effects or an optimal selection rule.

```sh
python -B -m unittest -q
python -B study.py --out /tmp/f3cf1-reproduced
python -B followup.py --out /tmp/f3cf1-follow
python -B foldover.py examples/nist-seven.json -o /tmp/f3cf1-nist.json
cmp results/nist-seven.json /tmp/f3cf1-nist.json
for f in raw.csv summary.csv oracle.csv; do cmp "results/$f" "/tmp/f3cf1-reproduced/$f"; done
diff -qr results/followup /tmp/f3cf1-follow
```

## Independent programs

I reran the complete independently written Python block in [C-v1.md](C-v1.md) against the fresh outputs above, replacing its output prefix `/tmp/f3c` with `/tmp/f3cf`. I then ran the following independent final checks from the project directory with `OPENBLAS_NUM_THREADS=1 python -B`.

```python
from pathlib import Path
import csv,json,subprocess,tempfile,os,shutil,itertools
import numpy as np
def run(*a):return subprocess.run(['python','-B',*map(str,a)],capture_output=True)
with tempfile.TemporaryDirectory() as d:
    for entry,src,extra in [('foldover.py','examples/screen.json',[]),('attribution.py','results/followup/separate.csv',['--focus','A,BD,CE'])]:
        p=Path(d)/Path(src).name;shutil.copyfile(src,p);before=p.read_bytes()
        link=p.with_suffix('.link');hard=p.with_suffix('.hard')
        link.symlink_to(p);os.link(p,hard)
        for dest in [p,link,hard]:
            rr=run(entry,p,*extra,'-o',dest);assert rr.returncode==2 and p.read_bytes()==before
        rr=run(entry,p,*extra,'-o',Path(d)/(entry+'.json'));assert rr.returncode==0
        print(entry,'3 aliases preserved and separate output accepted')
R=Path('/tmp/f3cf1-follow');count=0
for f in R.glob('*.json'):
    data=json.loads(f.read_text()); focus=data['focus']
    rows=list(csv.DictReader(f.with_suffix('.csv').open()))
    terms=['1',*data['factors'],*[''.join(z) for z in itertools.combinations(data['factors'],2)]]
    for s in data['stages']:
        obs=rows[:s['total_runs']]
        x=np.array([[1 if t=='1' else np.prod([int(r[c]) for c in t]) for t in terms] for r in obs]);y=[float(r['y']) for r in obs]
        rank=np.linalg.matrix_rank(x);assert rank==s['rank']
        coeff=np.linalg.lstsq(x,y,rcond=None)[0]
        for t in focus:
            j=terms.index(t); d=np.linalg.matrix_rank(np.delete(x,j,axis=1));assert d==s['rank_after_removing'][t]
            value=s['cumulative_ols'][t]
            assert (d<rank and value is not None and abs(value-coeff[j])<1e-10) or (d==rank and value is None)
        count+=1
print('independent followup SVD:',count,'stages')
```

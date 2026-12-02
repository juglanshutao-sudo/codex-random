# Independent check

Execute from the archived project directory. Raw output is saved in `independent.log`.

```sh
python3 -B - <<'PY'
import csv,gzip,math,statistics,subprocess,sys,tempfile
from collections import Counter
from pathlib import Path
from statistics import NormalDist
from fractions import Fraction
n,k,h=51,19,33
def probability(less,le):
    m=range(n+1); pm=lambda i,p:math.comb(n,i)*p**i*(1-p)**(n-i)
    return 1-sum(pm(i,le) for i in m if i<k)-sum(pm(i,less) for i in m if i>=h)
normal=NormalDist().cdf
for target,less,le in [('raw',.5,.5),('shifted latent',normal(-.6),normal(-.6)),('shifted rounded',normal(-.6),normal(1.4))]:
    print(target,'theoretical covered probability',round(probability(less,le),8))
with gzip.open('evidence/main/trials.csv.gz','rt') as f: rows=list(csv.DictReader(f))
raw={r['trial_seed']:int(r['covers_latent']) for r in rows if (r['n'],r['width'],r['method'])==('51','0.0','percentile')}
shift={r['trial_seed']:r for r in rows if (r['n'],r['width'],r['phase'],r['method'])==('51','2.0','0.2','percentile')}
assert raw.keys()==shift.keys() and len(shift)==1000
pairs=Counter((v,int(shift[key]['covers_latent'])) for key,v in raw.items());diff=[v-int(shift[key]['covers_latent']) for key,v in raw.items()]
print('raw/rounded paired hit categories',dict(sorted(pairs.items())),'loss',statistics.mean(diff),'SE',round(statistics.stdev(diff)/len(diff)**.5,6))
assert abs(sum(int(r['covers_rounded']) for r in shift.values())/1000-probability(normal(-.6),normal(1.4)))<.01
with tempfile.TemporaryDirectory() as tmp:
    for loc,scale,tag in [('0','1','standard'),('.1','1e-20','small')]:
        out=Path(tmp)/tag
        command=[sys.executable,'-B','study.py','--sizes','7','--widths','0','--phases','0','--location',loc,'--scale',scale,'--replicates','20','--seed','42','--out',str(out)]
        run=subprocess.run(command,text=True,capture_output=True);assert run.returncode==0,run.stderr
        summary=next(r for r in csv.DictReader((out/'summary.csv').open()) if r['method']=='sign')
        with gzip.open(out/'trials.csv.gz','rt') as f: record=next(r for r in csv.DictReader(f) if r['method']=='sign')
        print('raw sign',loc,scale,'coverage',summary['latent_coverage'],'collapse',summary['collapse_rate'],'first record',[(k,record[k]) for k in ('lo','hi','latent_median','covers_latent')])
    bad=subprocess.run([sys.executable,'-B','study.py','--sizes','6','--out',str(Path(tmp)/'bad')],text=True,capture_output=True)
    print('bad sample size',bad.returncode,bad.stderr.splitlines()[-1]);assert bad.returncode==2
PY
```

# Executable independent V3 check

Run this from the archived project directory. The Markdown file preserves the exact command.

```sh
python3 -B - <<'PY'
import csv,gzip,math,json,subprocess,sys,tempfile
from fractions import Fraction as F
from pathlib import Path
from statistics import NormalDist
import plot
with tempfile.TemporaryDirectory() as t:
    base=Path(t); saved=[]
    for loc,sig,name in [('0','1','standard'),('.1','1e-20','tiny')]:
        out=base/name
        subprocess.run([sys.executable,'-B','study.py','--sizes','7','25','--widths','.25','1','--phases','.2','.5','--location',loc,'--scale',sig,'--replicates','20','--seed','42','--out',str(out)],check=True,capture_output=True)
        with gzip.open(out/'trials.csv.gz','rt') as f: raw=[r for r in csv.DictReader(f) if F(r['width'])==0]
        saved.append(raw)
        print(name,'raw sign n7 hits',sum(int(r['covers_latent']) for r in raw if r['method']=='sign' and r['n']=='7'))
        for r in raw:
            lo,hi,mu=map(F,(r['lo_exact'],r['hi_exact'],r['latent_exact']))
            assert lo < hi and int(lo<=mu<=hi)==int(r['covers_latent'])
    for ref,mod in zip(*saved):
        for f in ['lo_exact','hi_exact']:assert F(mod[f])==F('.1')+F('1e-20')*F(ref[f])
        assert ref['covers_latent']==mod['covers_latent']
    print('Raw paired rows transformed exactly',len(saved[0]))
    fig=plot.figure(base/'tiny'/'summary.csv')
    print('Alternate plot',[(ax.get_title(),[(series.get_label(),len(series.lines[0].get_xdata())) for series in ax.containers]) for ax in fig.axes])
    for ax in fig.axes:assert len(ax.containers)==4 and all(len(s.lines[0].get_xdata())==3 for s in ax.containers)
    cfg=json.load(open('evidence/main/config.json'))
    cfg.update(sizes=[51],widths=['0','2','4','6','8','10','1e300'],phases=['1/100','1/5'],scale='1')
    for sig in ['1','1e-300']:
        cfg['scale']=sig; file=base/'cfg.json';file.write_text(json.dumps(cfg));out=base/('oracle'+sig+'.csv')
        run=subprocess.run([sys.executable,'-B','population.py',str(file),str(out)],text=True,capture_output=True)
        assert run.returncode==0,run.stderr
        rows=list(csv.DictReader(out.open()))
        print('sigma',sig,'rows',len(rows),'finite',all(math.isfinite(float(r['population_coverage'])) for r in rows))
        if sig=='1':
            for w in (2,4,6,8,10):
                r=next(r for r in rows if r['method']=='percentile' and r['target']=='latent' and F(r['phase'])==F('.01') and F(r['width'])==w)
                p=math.erfc(float((F('.5')-F('.01'))*w)/math.sqrt(2))/2
                mass=math.fsum(math.comb(51,j)*p**j*(1-p)**(51-j) for j in range(19,33))
                print('width',w,'computed',r['population_coverage'],'nonnegative binomial mass',format(mass,'.15g'))
        else:
            zero=[r for r in rows if r['method']=='percentile' and F(r['width'])==F('1e300') and r['phase']=='1/5']
            print('extreme ratio',[(r['target'],r['population_coverage']) for r in zero])
            assert {r['target']:float(r['population_coverage']) for r in zero}=={'latent':0,'rounded':1}
r=next(r for r in csv.DictReader(open('evidence/population.csv')) if r['n']=='51' and r['method']=='percentile' and r['target']=='latent' and r['width']=='2' and r['phase']=='1/5')
q=math.erfc(.6/math.sqrt(2))/2
expected=math.fsum(math.comb(51,j)*q**j*(1-q)**(51-j) for j in range(19,33)); print('primary',r['population_coverage'],'independent',expected)
assert abs(float(r['population_coverage'])-expected)<5e-15
PY
```

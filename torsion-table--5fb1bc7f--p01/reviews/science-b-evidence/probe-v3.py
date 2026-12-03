"""Run in frozen P01. Use high-precision zeta tail plus rapidly converging tanh correction."""
import json,subprocess,sys,tempfile
from pathlib import Path
import mpmath as mp
mp.mp.dps=40
S=(1-mp.mpf(1)/32)*mp.zeta(5)
def errors(r,m):
    r=mp.mpf(r)
    oddsum=S-sum(2/(mp.exp(k*mp.pi*r)+1)/k**5 for k in range(1,35,2))
    ref=r/3-64*oddsum/mp.pi**5
    guess=(r-(mp.mpf('.63') if m=='green_eq10' else 0))/3
    return (guess/ref-1,ref/guess-1)
def run(*args):
    print('$ python',*args)
    subprocess.run([sys.executable,*map(str,args)],check=True)
with tempfile.TemporaryDirectory() as td:
    d=Path(td)
    run('cli.py','solve','examples/split-decision.json','--out',d/'s')
    row=json.loads((d/'s/selection.json').read_text())['methods']['thin_strip']
    assert row['J']['status']=='outside' and row['twist']['status']=='within'
    for pct in ['5','.002','.0137']:
        run('cli.py','sweep','--tolerance-pct',pct,'--out',d/'t')
        t=mp.mpf(pct)/100
        models=json.loads((d/'t/tolerance.json').read_text())['methods']
        for m,k in models.items():
            for index,q in enumerate(['J','twist']):
                data=k[q]
                for edge in data['crossings']:
                    a,b=edge['bracket']
                    assert b-a<1e-7 and ((abs(errors(a,m)[index])<=t)!=(abs(errors(b,m)[index])<=t))
                for i in range(311):
                    r=1+i/10
                    inside=any(l<=r<=h for l,h in data['within_intervals'])
                    assert inside==(abs(errors(r,m)[index])<=t)
                print(pct,m,q,[c['direction'] for c in data['crossings']],data['within_intervals'], '311 checks pass')

"""Run complete public CLI, independently predict detuned optimum and threshold limits."""
import json,math,subprocess,sys,tempfile
from pathlib import Path
def cli(*args):
    r=subprocess.run([sys.executable,'duct.py',*map(str,args)],capture_output=True,text=True,check=True)
    print('$ python duct.py',*args,r.stdout.strip())
with tempfile.TemporaryDirectory() as td:
    d=Path(td); f=d/'i.json';base=json.loads(Path('examples/nominal.json').read_text())
    for i,(p,t) in enumerate([(13,64),(-17,64),(13,63.99999),(13,64.00001),(19,1.5),(-19,1.5)]):
        f.write_text(json.dumps(dict(base,inlet_cm2=1,outlet_cm2=9,length_pct=p,threshold_pct=t)))
        cli('analyze',f,d/str(i))
        result=json.loads((d/str(i)/'summary.json').read_text())
        g=result['geometric']; direct=result['direct']
        assert direct['band']['status']==('censored' if t>=64 else 'outside')
        best=g['best'];anchor=1/(1+p/100)
        assert abs(best['frequency']-anchor)<1e-14 and best['min_r']<1e-28
        if t>=64:
            lower,upper=.1,1.9
        else:
            A=64/36
            angle=math.acos(math.sqrt((t/100)/(1-t/100)/A))
            lower=max(.1,anchor*2*angle/math.pi);upper=min(1.9,anchor*(2-2*angle/math.pi))
        observed=best['band']; delta=max(abs(observed['low']-lower),abs(observed['high']-upper))
        print('length error, threshold, design-band status, optimum, independent min-band, endpoint delta:',p,t,g['band']['status'],best['frequency'],[lower,upper],delta)
        assert delta<2e-10

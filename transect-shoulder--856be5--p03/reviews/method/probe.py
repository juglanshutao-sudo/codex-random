import csv, json, sys, subprocess, tempfile
from pathlib import Path
from math import exp, sqrt
import numpy as np
from scipy.integrate import quad
from scipy.optimize import minimize_scalar
src=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(src))
from model import fit
for ys in ([0,1,2,3],[8,23,51,66],[60,65,80],[0],[.01],[]):
    f=fit(ys,1,100)
    # Compare likelihood over log sigma by direct quadrature in standardized units.
    if ys and max(ys)>0:
        squares=sum(v*v for v in ys)
        def nll(logsigma):
            sigma=np.exp(logsigma)
            integral=sigma*quad(lambda u:exp(-.5*u*u),0,min(40,100/sigma))[0]
            return len(ys)*np.log(integral)+squares/(2*sigma*sigma)
        o=minimize_scalar(nll,bounds=(-10,20),method='bounded',options={'xatol':1e-10})
        candidate=np.log(f['sigma_m']) if f['sigma_m'] else 20
        assert abs(nll(candidate)-o.fun)<1e-8
    print(ys,f)
with tempfile.TemporaryDirectory() as d:
    p=Path(d)/'twice.csv'
    for data in ['distance_m,distance_m\n1,99\n','distance_m,distance_m\n99,1\n','distance_m\n5e-324\n']:
        p.write_text(data)
        t=subprocess.run([sys.executable,str(src/'transect.py'),'fit',str(p),'--width-m','100','--length-km','1'],capture_output=True,text=True)
        print('CLI',data.splitlines(),t.returncode,t.stdout.strip(),t.stderr.strip())
rows=list(csv.DictReader((src/'demo/study/replicates.csv').open()))
group=[r for r in rows if float(r['length_km'])==80 and float(r['sigma_true_m'])==50 and float(r['g0'])==1 and int(r['n'])>=3]
g=np.array([abs(float(r['strip_per_km2'])-30)-abs(float(r['corrected_per_km2'])-30) for r in group])
print('primary n, paired MAE gain and interval',len(g),g.mean(),g.mean()+np.array([-1,1])*1.96*g.std(ddof=1)/sqrt(len(g)))

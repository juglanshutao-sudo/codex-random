"""Independent LOS reference for double shells at the two limits, plus hand-drawn known-center profiles."""
import csv,json,math,subprocess,sys,tempfile
from pathlib import Path
import numpy as np
from scipy.integrate import quad
def run(*args):
    p=subprocess.run([sys.executable,'rim.py',*map(str,args)],capture_output=True,text=True,check=True)
    print('$ python rim.py',*args,p.stdout.strip())
    return json.loads(p.stdout)
def ray(b,center,sigma):
    end=math.sqrt((1-b)*(1+b))
    radii=[center+i*sigma for i in (-16,-8,-4,-2,-1,0,1,2,4,8,16)]
    pts=[math.sqrt((r-b)*(r+b)) for r in radii if b<r<1]
    return 2*quad(lambda s:math.exp(-.5*((math.hypot(b,s)-center)/sigma)**2),0,end,points=pts,epsabs=1e-14,limit=80)[0]
with tempfile.TemporaryDirectory() as td:
    p=Path(td)/'s.csv'
    for n,w,sep in [(64,.001,56),(64,.01,2),(32,.12,4),(32,24,16),(17,.65,13)]:
        result=run('synth',p,'--cells',n,'--width',w,'--separation',sep,'--noise',0)
        rows=list(csv.DictReader(p.open()));b=np.array([float(r['radius']) for r in rows])
        y=np.array([float(r['clean']) for r in rows])
        left=n//2-sep//2
        ref=np.array([sum(ray(q,b[idx],w/n) for idx in [left,left+sep]) for q in b])
        e=max(abs(y-ref))/max(ref); bound=result['max_error_over_peak_bound']
        print('grid,width,gap,measured,bound',n,w,sep,e,bound)
        assert e <= bound <= .009
    for v,code in [(.8,'resolved'),(.8001,'shallow_valley'),(.7,'resolved')]:
        p.write_text('radius,density\n' + ''.join(f'{(i+.5)/8},{x}\n' for i,x in enumerate([0,.6,1,v,1,.5,0,0])))
        result=run('diagnose',p,2,4)
        assert result['reason']==code and result['pair']==[2,4] and result['valley_index']==3

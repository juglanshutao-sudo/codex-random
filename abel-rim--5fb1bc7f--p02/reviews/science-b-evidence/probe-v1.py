"""Run from an extracted P02 project. Gaussian LOS reference uses adaptive quadrature."""
import csv, json, math, subprocess, sys, tempfile
from pathlib import Path
import numpy as np
from scipy.integrate import quad
def run(*args):
    r=subprocess.run([sys.executable,*map(str,args)],check=True,text=True,capture_output=True)
    print('$ python',*args, r.stdout.strip(),r.stderr.strip())
def gauss_column(b,center,sigma):
    end=math.sqrt(1-b*b)
    # Split at the intersections with center and multiple Gaussian isodensity shells.
    radial=[center+k*sigma for k in (-16,-8,-4,-2,-1,0,1,2,4,8,16)]
    cuts=sorted({math.sqrt((r-b)*(r+b)) for r in radial if b<r<1})
    return 2*quad(lambda s:math.exp(-0.5*((math.hypot(b,s)-center)/sigma)**2),
                  0,end,points=cuts,epsabs=2e-14,epsrel=1e-12,limit=100)[0]
with tempfile.TemporaryDirectory() as tmp:
    out=Path(tmp)
    run('-m','unittest','discover','-s','tests','-v')
    run('rim.py','study',out/'study')
    for w in [1.35,.65,.12,.03,.01,.001]:
        n=32
        src=out/'obs.csv';dest=out/'rec.csv'
        run('rim.py','synth',src,'--cells',n,'--separation',0,'--width',w,'--noise',0)
        run('rim.py','invert',src,dest,'--lambda',0)
        rows=list(csv.DictReader(src.open()))
        b=np.array([float(x['radius']) for x in rows])
        y=np.array([float(x['clean']) for x in rows])
        center=b[n//2]; reference=np.array([gauss_column(x,center,w/n) for x in b])
        print('width, synth_peak, independent_peak, peak_relative_error, max_abs_error / independent_peak:',
              w,max(y),max(reference),max(y)/max(reference)-1,max(abs(y-reference))/max(reference))

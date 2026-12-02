"""Run from the frozen project directory."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import math
import subprocess
import sys
import numpy as np
sys.path.insert(0,str(Path.cwd()))
import frame_noise as fn

def design(n,l,h,f):
    return dict(samples=n,length=l,hops=h,hann_floors=f,trials=10,seed=3)

for h in [3,5,10]:
    n,l=30,7
    f=0.13
    r=fn.run_case(dict(samples=n,length=l,seed=99,trials=300),h,f)
    window=(1-np.cos(2*np.pi*np.arange(l)/l))/2+f
    window/=np.sqrt((window**2).mean())
    mat=np.zeros((n//h*l,n),complex)
    for i in range(n//h):
        mat[i*l:(i+1)*l,(i*h+np.arange(l))%n]=np.fft.fft(np.eye(l),axis=0,norm='ortho')*window
    sv=np.linalg.svd(mat,compute_uv=False)
    if mat.shape[0]<n:
        assert r['status']=='singular' and np.all(mat[:,r['weakest_sample']]==0)
        print('H',h,'singular, known exact zero column',r['weakest_sample'])
    else:
        white=np.sqrt(np.sum(1/sv**2)/mat.shape[0])
        worst=1/min(sv)
        print('H',h,'dense SVD white/worst',white,worst)
        assert np.allclose([white,worst],[r['white_predicted_rms'],r['worst_predicted']])

with TemporaryDirectory() as tmp:
    d=Path(tmp)
    for f in [0.,1e-80,1e-180]:
        config=design(4,4,[4],[f])
        path=d/'design.json'
        output=d/f'{f}.json'
        path.write_text(json.dumps(config))
        res=subprocess.run([sys.executable,'-B','frame_noise.py',str(path),'--output',str(output)],capture_output=True,text=True)
        print('design=',config,'exit=',res.returncode)
        print(res.stdout.strip(),res.stderr.strip())
        A=fn.PeriodicSTFT(4,fn.window(4,f),4)
        coeff=A.analysis(np.eye(4)[0])
        print('independent hypot applied to returned Ae0:',math.hypot(*np.abs(coeff).ravel()),'max coefficient=',np.max(abs(coeff)))
        if f==1e-80:
            en=fn.measured_energies(A,3,10)
            scale=float(np.max(en))
            se=float(np.std(en/scale,ddof=1)/np.sqrt(len(en))*scale)
            print('scaled finite SE from same draws:',se)
        if output.exists():
            row=json.loads(output.read_text())['cases'][-1]
            print('returned status, passed:',row['status'],row['passed'])

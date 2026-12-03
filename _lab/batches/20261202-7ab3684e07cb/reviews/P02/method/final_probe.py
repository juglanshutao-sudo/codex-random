"""Run from frozen P02 project; challenge CLI and compare actual phase gains with pinv."""
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path
import numpy as np
from scipy.linalg import dft

with tempfile.TemporaryDirectory() as t:
    t=Path(t); src=t/"design.json"; out=t/"output.json"
    for floor in [0.,1e-80,1e-155,1e-180,1e-200,1e-210]:
        src.write_text(json.dumps(dict(samples=8,length=8,hops=[8],trials=40,seed=8,hann_floors=[floor])))
        out.write_text("sentinel")
        p=subprocess.run([sys.executable,"-B","frame_noise.py",src,"--output",out],capture_output=True,text=True)
        if floor==0:
            r=json.loads(out.read_text())['cases'][1]; assert r['status']=='singular' and r['null_coeff_norm']==0
        elif floor==1e-80:
            r=json.loads(out.read_text())['cases'][1]
            assert r['status']!="singular" and not r["passed"] and math.isfinite(r["white_squared_se"])
        else:
            assert p.returncode==2 and out.read_text()=="sentinel" and "numerical range" in p.stderr
        print("floor",floor,"exit",p.returncode,p.stderr.strip())
    for n,l,h in [(18,9,6),(36,7,4),(12,5,4)]:
        src.write_text(json.dumps(dict(samples=n,length=l,hops=[h],trials=40,seed=29,hann_floors=[0.07])))
        p=subprocess.run([sys.executable,"-B","phase_scan.py",src,"--output",out],capture_output=True,text=True)
        assert p.returncode==0,p.stderr
        for r in json.loads(out.read_text())["cases"]:
            win=np.ones(l) if r["floor"] is None else np.hanning(l+1)[:-1]+r["floor"]
            win=win*np.sqrt(l)/np.linalg.norm(win)
            mat=np.vstack([dft(l,scale='sqrtn') @ np.diag(win) @ np.roll(np.eye(n),-s,axis=0)[:l] for s in range(0,n,h)])
            inv=np.linalg.pinv(mat)
            a=np.arange(n//h)+1
            ph=np.exp(1j*(a*a+3*a)) # different phases per frame from product
            gains=[]
            for q in range(l):
                z=np.outer(ph,np.exp(-2j*np.pi*q*np.arange(l)/l)).ravel()/math.sqrt(mat.shape[0])
                gains.append(float(np.linalg.norm(inv@z)))
            published=[v["measured_gain"] for v in r["offsets"]]
            assert np.allclose(gains,published,rtol=1e-10,atol=1e-13)
            assert np.isclose(r["coherent_rms_across_offsets"], np.linalg.norm(inv,'fro')/math.sqrt(mat.shape[0]))
            print("shape",mat.shape,r["window"],"max abs difference",max(abs(a-b) for a,b in zip(gains,published)))

import json, math, subprocess, sys, tempfile
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path.cwd()))
from phase_scan import scan
with tempfile.TemporaryDirectory() as td:
    p=Path(td)/'design.json';out=Path(td)/'result.json'
    for floor,code in [(0,0),(1e-80,1),(1e-155,2),(1e-180,2),(1e-210,2)]:
        p.write_text(json.dumps(dict(samples=4,length=4,hops=[4],hann_floors=[floor],trials=10,seed=3)))
        out.write_text('sentinel')
        result=subprocess.run([sys.executable,'frame_noise.py',str(p),'--output',str(out)],capture_output=True,text=True)
        assert result.returncode==code,(floor,result.stdout,result.stderr)
        if code==2:
            assert out.read_text()=='sentinel' and 'range' in result.stderr; print(floor,code,result.stderr.strip())
        else:
            c=json.loads(out.read_text())['cases'][-1]
            if floor: assert math.isclose(c['white_squared_se'],2.0684584966324968e158,rel_tol=2e-14)
            else: assert c['status']=='singular'
            print(floor,code,c['status'],c.get('white_squared_se'))
# Explicit complex DFT in an independently enumerated sample/frame matrix.
for n,L,h in [(21,5,3),(28,8,7),(24,6,8)]:
    floor=.27
    rows=[];w=floor+np.sin(np.arange(L)*np.pi/L)**2;w*=np.sqrt(L)/np.linalg.norm(w)
    for start in range(0,n,h):
        for k in range(L):
            row=np.zeros(n,dtype=complex)
            for q in range(L): row[(start+q)%n]=w[q]*np.exp(-2j*np.pi*k*q/L)/np.sqrt(L)
            rows.append(row)
    A=np.asarray(rows);computed=scan(n,L,h,floor,19)
    if np.linalg.matrix_rank(A)<n:
        assert computed['status']=='singular'
        print('rank deficient',n,L,h);continue
    pinv=np.linalg.pinv(A);errors=[]
    for rec in computed['offsets']:
        q=rec['offset'];M=n//h
        z=np.array([np.exp(1j*(f*f*.233-2*np.pi*k*q/L))/np.sqrt(M*L) for f in range(M) for k in range(L)])
        g=np.linalg.norm(pinv@z);errors.append(abs(g-rec['measured_gain']))
    assert max(errors)<1e-12
    assert abs(np.linalg.norm(pinv,'fro')/np.sqrt(len(rows))-computed['coherent_rms_across_offsets'])<1e-12
    print('explicit pseudoinverse, alternate quadratic frame phases',n,L,h,'max discrepancy',max(errors))

"""Run geometry checks, then exercise the public CLI and parse its TRC export."""
import csv
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import numpy as np
from rigid import FitError, Rig, read_trial, transform

BASE=Path(__file__).resolve().parent


def gold():
    anchor=np.array([[25,36,72],[0,0,0],[100,0,0],[0,80,0],[0,0,90]],dtype=float)
    pts=[]
    for i in range(40):
        a,b=i*.034,i*.015
        rz=np.array([[np.cos(a),-np.sin(a),0],[np.sin(a),np.cos(a),0],[0,0,1]])
        rx=np.array([[1,0,0],[0,np.cos(b),-np.sin(b)],[0,np.sin(b),np.cos(b)]])
        pts.append(anchor @ rx @ rz + [i,2*i,-4*i])
    true=np.array(pts)
    pts=true.copy()
    pts[18:23,0]=np.nan
    pts[20,1]=np.nan
    gap,=Rig(pts,0,[1,2,3,4],(0,7)).review(.01)
    assert not gap['reasons']
    np.testing.assert_allclose([x[1] for x in gap['frames']],true[18:23,0],atol=1e-10)
    pts[21,1:3]=np.nan
    gap,=Rig(pts,0,[1,2,3,4],(0,7)).review(.01)
    assert 'few_donors' in gap['reasons']
    pts[19,1,1]+=35
    gap,=Rig(pts,0,[1,2,3,4],(0,7)).review(.01)
    assert 'donor_drift' in gap['reasons']
    pts[22,1:]=np.arange(4)[:,None]*np.ones(3)
    gap,=Rig(pts,0,[1,2,3,4],(0,7)).review(.01)
    assert 'collinear' in gap['reasons']
    mirrored=anchor.copy()
    mirrored[:,0]*=-1
    r,t=transform(anchor,mirrored)
    assert np.linalg.det(r)>.999 and np.linalg.norm(anchor@r+t-mirrored)>1.
    print('gold: animated 3D transform, partial donors, dropout, deformation, rank and proper rotation OK')


def cli(tmp):
    source=BASE/'samples/masked.c3d'
    t=read_trial(source)
    orig=read_trial(BASE/'samples/pelvis.c3d')
    cmd=[sys.executable,str(BASE/'repair.py'),str(source),'--target','R.ASIS','--donors',*t.labels[1:],'--cal','0:44']
    env=dict(os.environ,MPLCONFIGDIR=str(tmp/'mpl'),XDG_CACHE_HOME=str(tmp/'cache'))
    def run(extra):
        return subprocess.run(cmd+extra,env=env,capture_output=True,text=True)
    select=tmp/'export'
    out=run(['--out',str(select),'--select','295:309'])
    assert out.returncode==0,out.stderr
    assert run(['--out',str(select)]).returncode==2
    refusal=tmp/'refuse'
    assert run(['--select','80:94','--out',str(refusal)]).returncode==2 and not refusal.exists()
    gaps=json.loads((select/'review.json').read_text())['gaps']
    assert [g['selected'] for g in gaps]==[False,False,True]
    with (select/'selected.trc').open() as f:
        rows=list(csv.reader(f,delimiter='\t'))
    assert rows[3][2::3]==t.labels and float(rows[2][0])==t.hz
    frames=np.array([int(r[0]) for r in rows[6:]])
    np.testing.assert_array_equal(frames,np.arange(len(frames))+t.first)
    xyz=np.array([[float(v) if v else np.nan for v in r[2:]] for r in rows[6:]]).reshape(t.xyz.shape)
    keep=np.ones(xyz.shape[:2],dtype=bool)
    keep[295:310,0]=False
    np.testing.assert_array_equal(xyz[keep],t.xyz[keep])
    errors=np.linalg.norm(xyz[~keep]-orig.xyz[~keep],axis=1)
    assert np.isfinite(errors).all()
    print(f'CLI: {len(frames)} TRC rows; exactly 15 selected marker frames changed; RMSE {np.mean(errors**2)**.5:.3f} mm; refusal and overwrite guards OK')


if __name__=='__main__':
    gold()
    with tempfile.TemporaryDirectory() as d:
        cli(Path(d))

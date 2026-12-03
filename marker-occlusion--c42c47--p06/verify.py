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



def frozen_v0():
    """Replay the frozen pooled policy and compare each original decision and error."""
    trial=read_trial(BASE/'samples/pelvis.c3d')
    with (BASE/'research/v0/windows.csv').open() as f:
        windows=list(csv.DictReader(f))
    with (BASE/'research/v0/errors.csv').open() as f:
        errors=list(csv.DictReader(f))
    cursor=0
    for row in windows:
        col=trial.labels.index(row['target'])
        lo,size=int(row['start']),int(row['length'])
        hi=lo+size
        xyz=trial.xyz.copy()
        xyz[lo:hi,col]=np.nan
        gap,=Rig(xyz,col,[i for i in range(4) if i!=col],(0,45)).review(8)
        geometry_ok=all(r not in {'few_donors','collinear','donor_drift'} for r in gap['reasons'])
        pooled_ok=gap['n']>=5 and gap['p95']<=8 and geometry_ok
        assert int(pooled_ok)==int(row['accepted'])
        np.testing.assert_allclose(gap['p95'],float(row['holdout_p95_mm']),rtol=1e-10)
        for i,pred,_,_ in gap['frames']:
            alpha=(i-lo+1)/(size+1)
            truth=trial.xyz[i,col]
            linear=xyz[lo-1,col]*(1-alpha)+xyz[hi,col]*alpha
            ref=errors[cursor]
            assert int(ref['frame'])==i and ref['target']==row['target']
            np.testing.assert_allclose([np.linalg.norm(pred-truth),np.linalg.norm(linear-truth)],
                                       [float(ref['rigid_mm']),float(ref['linear_mm'])],rtol=1e-10,atol=1e-10)
            cursor+=1
    assert len(windows)==48 and cursor==len(errors)==800
    print('V0 frozen replay: 48 pooled decisions and 800 paired frame errors match')


def bilateral():
    anchor = np.array([[10,20,40],[0,0,0],[80,0,0],[0,90,0],[0,0,100]],float)
    clean = np.tile(anchor,(64,1,1))
    clean[35:45,0] = np.nan
    def review(data,cal=(0,8)):
        gap, = Rig(data,0,[1,2,3,4],cal).review(8.)
        return gap
    for side,a,b in [('left',20,35),('right',45,60)]:
        x = clean.copy()
        x[a:b,1:4] = np.nan
        gap = review(x)
        assert gap['reasons']==[f'{side}_support']
        assert gap['sides'][side]=={'n':0,'p95_mm':None}
        assert gap['sides']['right' if side=='left' else 'left']['n']==15
        assert gap['probes'][side]['reason']=='few_donors'
    gap = review(clean)
    assert not gap['reasons'] and all(s['n']==15 for s in gap['sides'].values())
    assert all(not p['reason'] and p['n']==10 for p in gap['probes'].values())
    assert max(p['linear_rmse_mm'] for p in gap['probes'].values()) < 1e-10
    gap = review(clean,(0,33))
    assert gap['reasons']==['left_support'] and gap['sides']['left']['n']==2
    assert gap['probes']['left']['reason']=='calibration_overlap'
    x = clean.copy()
    x[45,0] += 40
    x[46,0] += 40
    gap = review(x)
    assert gap['reasons']==['right_error']
    edge=clean.copy()
    edge[:3,0]=np.nan
    leading = Rig(edge,0,[1,2,3,4],(6,12)).review(8)[0]
    assert 'left_support' in leading['reasons'] and leading['probes']['left']['reason']=='trial_edge'
    print('bilateral: left-only, right-only, both sides, calibration overlap, one-sided error, file edge OK')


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
    preview = tmp/'inspection'
    assert run(['--out',str(preview)]).returncode==0
    assert (select/'review.png').read_bytes() != (preview/'review.png').read_bytes()
    with (preview/'selected.trc').open() as f:
        untreated=list(csv.reader(f,delimiter='\t'))[6:]
    preview_xyz=np.array([[float(v) if v else np.nan for v in row[2:]] for row in untreated]).reshape(t.xyz.shape)
    np.testing.assert_array_equal(preview_xyz,t.xyz)
    with (preview/'patch.csv').open() as f:
        assert all(row['selected']=='False' for row in csv.DictReader(f))
    with (select/'patch.csv').open() as f:
        patch=list(csv.DictReader(f))
    assert [int(r['frame']) for r in patch if r['selected']=='True']==list(range(295,310))
    for row in patch:
        g=next(g for g in gaps if g['first']==int(row['gap_first']))
        for side in ('left','right'):
            assert int(row[f'{side}_n'])==g['holdout'][side]['n']
            assert float(row[f'{side}_p95_mm'])==g['holdout'][side]['p95_mm']
    with (select/'comparison.csv').open() as f:
        probes=list(csv.DictReader(f))
    assert len(probes)==6 and all(float(r['rigid_rmse_mm'])>float(r['linear_rmse_mm']) for r in probes)
    print('review: 0 vs 15 frames, distinct PNGs, matching patch / TRC, 6 same-length paired probes OK')
    errors=np.linalg.norm(xyz[~keep]-orig.xyz[~keep],axis=1)
    assert np.isfinite(errors).all()
    print(f'CLI: {len(frames)} TRC rows; exactly 15 selected marker frames changed; RMSE {np.mean(errors**2)**.5:.3f} mm; refusal and overwrite guards OK')


if __name__=='__main__':
    gold()
    bilateral()
    frozen_v0()
    with tempfile.TemporaryDirectory() as d:
        cli(Path(d))

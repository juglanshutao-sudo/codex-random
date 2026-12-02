from pathlib import Path
import csv,json,math,hashlib
import numpy as np
from PIL import Image
E=Path(__file__).parent

def read(path):return list(csv.DictReader(path.open()))
def vec(row,keys):return np.array([float(row[k]) for k in keys])
COORD=('bx','by','cx','cy');VEL=('vbx','vby','vcx','vcy')
checked=[]
for folder in ('composition','legacy-study','composed-demo'):
    prod=Path('evidence')/({'legacy-study':'study'}.get(folder,folder))
    for path in prod.iterdir():
        if not path.is_file() or path.name=='timings.csv':continue
        q=E/folder/path.name
        assert q.exists() and q.read_bytes()==path.read_bytes(),(folder,path.name)
        checked.append(str(q.relative_to(E)))
regular=read(E/'composition/regular.csv'); orders=read(E/'composition/orders.csv');pairs=read(E/'composition/pairs.csv')
assert len(regular)==72 and len(pairs)==12
for row in regular:
    factor={'rattle':2,'rk4':4,'triple':6}[row['method']]
    stages=3 if row['method']=='triple' else 1
    assert row['status']==row['reverse_status']=='ok'
    assert int(row['force'])==int(row['requested_force'])==factor*int(row['steps'])
    assert int(row['reverse_force'])==int(row['force'])
    assert int(row['initialization_solves'])==2 and int(row['reverse_initialization_solves'])==0
    assert int(row['substeps_completed'])==int(row['substeps_attempted'])==stages*int(row['steps'])
    assert int(row['cost'])==sum(int(row[k]) for k in ('force','constraint','jacobian','solve'))
    assert (row['resolved']=='True')==(float(row['endpoint_m'])>10*float(row['oracle_gap_m']))
for row in orders:
    group=[r for r in regular if all(r[k]==row[k] for k in ('sign','drive','tolerance','method'))]
    fine=next(r for r in group if int(r['requested_force'])==int(row['fine_budget']))
    coarse=next(r for r in group if int(r['requested_force'])*2==int(row['fine_budget']))
    resolved=fine['resolved']==coarse['resolved']=='True'
    assert (row['resolved']=='True')==resolved
    if resolved:assert float(row['order'])==math.log2(float(coarse['endpoint_m'])/float(fine['endpoint_m']))
    else:assert row['order']==''
for p in pairs:
    group={r['method']:r for r in regular if all(r[k]==p[k] for k in ('sign','drive')) and r['tolerance']=='1e-12' and r['requested_force']==p['budget']}
    assert float(p['rattle_to_triple'])==float(group['rattle']['endpoint_m'])/float(group['triple']['endpoint_m'])
    assert float(p['rk4_to_triple'])==float(group['rk4']['endpoint_m'])/float(group['triple']['endpoint_m'])
traces=[]
for method in ('rattle','rk4','triple'):
    forward=read(E/f'composition/{method}-forward.csv'); backward=read(E/f'composition/{method}-backward.csv')
    row=next(r for r in regular if r['sign']=='1' and r['drive']=='2.0' and r['tolerance']=='1e-12' and r['requested_force']=='120' and r['method']==method)
    errors=[float(np.linalg.norm(vec(a,COORD+VEL)-vec(b,COORD+VEL))) for a,b in zip(reversed(forward),backward,strict=True)]
    assert float(row['return_norm_m'])==errors[-1] and float(row['mirrored_max_phase_m'])==max(errors)
    for trace in (forward,backward):
        work=0.; e0=float(trace[0]['energy_J']); previous=None
        for r in trace:
            q=vec(r,COORD);v=vec(r,VEL);t=float(r['time'])
            rods=np.array([q[:2],q[2:]-q[:2],q[2:]-[1.4,0.]])
            length=np.linalg.norm(rods,axis=1); target=np.array([.6,1.15,1.])
            rv=np.array([v[:2],v[2:]-v[:2],v[2:]])
            radial=max(abs(np.sum(rods*rv,axis=1))/length)
            energy=.5*np.array([1,1,1.6,1.6])@v**2+9.81*(q[1]+1.6*q[3])
            power=2*math.sin(3*t)*v[2]
            if previous:work+=(t-previous[0])*(power+previous[1])/2
            for a,b in [(max(abs(length-target)),float(r['length_m'])),(radial,float(r['radial_m_s'])),(energy,float(r['energy_J'])),(work,float(r['work_J'])),(energy-e0-work,float(r['balance_J']))]:
                assert abs(a-b)<3e-13,(method,t,a,b)
            previous=(t,power)
    traces.append(dict(method=method,rows_forward=len(forward),rows_backward=len(backward),return_norm=errors[-1],max_phase=max(errors)))
stress=read(E/'composition/stress.csv');assert len(stress)==9 and all(r['status']=='failed' for r in stress)
boundary=json.loads((E/'stage2-failure-run/summary.json').read_text());brows=read(E/'stage2-failure-run/trajectory.csv')
assert len(brows)==1 and boundary['failed_substage']==2 and boundary['force']==3
# Full video decode and per-frame comparison; deterministic render replays all 90 frames.
fresh=Image.open(E/'composed-motion.gif'); old=Image.open('evidence/composed-motion.gif')
assert fresh.n_frames==old.n_frames==90
hashes=[]; duration=0
for i in range(fresh.n_frames):
    fresh.seek(i);old.seek(i);a=fresh.convert('RGB');b=old.convert('RGB')
    assert a.size==b.size and a.tobytes()==b.tobytes()
    assert fresh.info.get('duration')==old.info.get('duration')
    duration+=fresh.info.get('duration',0);hashes.append(hashlib.sha256(a.tobytes()).hexdigest())
    if i in (0,22,45,67,89):
        initial=Image.open(E/f'initial-composed-frame-{i:03d}.png').convert('RGB')
        assert initial.tobytes()==b.tobytes()
    if i==89:a.save(E/'replayed-final.png')
assert len(set(hashes))==90
summary=dict(compared_nontiming_files=checked,regular_forward_calls=sum(int(r['force']) for r in regular),
             regular_backward_calls=sum(int(r['reverse_force']) for r in regular),regular_cells=len(regular),
             all_orders_pairs_budgets_recomputed=True,driven_trace_SI_audits=traces,
             loose_finest_triple=[r for r in orders if r['method']=='triple' and r['tolerance']=='1e-08' and r['fine_budget']=='960'],
             stress_failures=9,boundary_prefix_rows=len(brows),animation=dict(frames=90,duration_ms=duration,unique_frames=len(set(hashes)),all_pixels_durations_equal=True,frame_hashes=hashes))
(E/'replay-audit.json').write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps({k:v for k,v in summary.items() if k!='animation'},indent=2));print(json.dumps({k:v for k,v in summary['animation'].items() if k!='frame_hashes'}))

"""Frozen paired calibration and holdout protocol."""
from itertools import product
import csv
import json
from pathlib import Path
import numpy as np
from .model import fk
from .control import Arm, track, metrics

FIXED=[(a,.14) for a in (.002,.008,.025,.05,.09,.15)]
ADAPTIVE=list(product((.025,.075,.15),(.05,.14)))


def write_csv(file,rows):
    with open(file,'w',newline='') as out:
        writer=csv.DictWriter(out,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def case(group,clearance,dt,sd,holdout):
    b=1.7 if group=='far' else .5
    arm=Arm([.5,.3,.2],[0,b,-b],[-np.pi]*3,[np.pi]*3,[2]*3,dt)
    t=np.linspace(0,1,round(2/dt)+1)
    x,y=fk(arm.lengths,arm.q0)
    sign=-1 if holdout else 1
    if group=='far':
        path=np.column_stack((x+.035*(np.cos(2*np.pi*t)-1),y+sign*.035*np.sin(2*np.pi*t)))
    else:
        wave=np.sin(np.pi*t)**(4 if holdout else 2)
        r0=np.hypot(x,y)
        radius=r0+(1-clearance-r0)*wave
        angle=np.arctan2(y,x)+sign*.08*np.sin(2*np.pi*t)
        path=radius[:,None]*np.column_stack((np.cos(angle),np.sin(angle)))
    noise=np.random.default_rng(2602 if holdout else 1701).normal(0,sd,path.shape)
    return arm,path,noise


def matrix(holdout):
    groups=[('near',c) for c in ((.001,.009) if holdout else (.004,.016))]
    groups.append(('far',0.))
    if holdout:
        groups.append(('unreachable',-.025))
    for (group,c),dt,sd in product(groups,(.01,.025) if holdout else (.02,),(0.,.0004)):
        yield dict(group=group,clearance=c,dt=dt,noise_sd=sd),case(group,c,dt,sd,holdout)


def evaluate(conditions,method,params):
    rows=[]
    for meta,(arm,path,noise) in conditions:
        trace=track(arm,path,method,*params,noise=noise)
        rows.append(dict(**meta,method=method,amplitude=params[0],threshold=params[1],**metrics(trace)))
    return rows


def means(rows):
    return {k:float(np.mean([r[k] for r in rows])) for k in ('rms_m','peak_rad_s2','travel_ratio','saturated_fraction')}


def study(out):
    from .visual import comparison
    out=Path(out)
    out.mkdir(parents=True,exist_ok=True)
    calibration=list(matrix(False))
    chosen={'pinv':(0.,.14)}
    train=[]
    for method,grid in [('fixed-dls',FIXED),('adaptive-dls',ADAPTIVE)]:
        scores=[]
        for params in grid:
            rows=evaluate(calibration,method,params)
            train.extend(rows)
            scores.append(means(rows))
        ceiling=min(r['rms_m'] for r in scores)*1.1+1e-5
        winner=min((i for i,r in enumerate(scores) if r['rms_m']<=ceiling),
                   key=lambda i:scores[i]['peak_rad_s2'])
        chosen[method]=grid[winner]
    write_csv(out/'calibration.csv',train)
    (out/'selected.json').write_text(json.dumps(chosen,indent=2)+'\n')
    conditions=list(matrix(True))
    hold=[r for method,p in chosen.items() for r in evaluate(conditions,method,p)]
    write_csv(out/'holdout.csv',hold)
    groups={g:{m:means([r for r in hold if r['method']==m and r['group']==g]) for m in chosen}
            for g in ('near','far','unreachable')}
    a,f=groups['near']['adaptive-dls'],groups['near']['fixed-dls']
    result=dict(groups=groups,H1=bool(a['rms_m']<=1.1*f['rms_m']+1e-5 and
                                      a['peak_rad_s2']<=.7*f['peak_rad_s2']+1e-6),
                H2=bool(groups['far']['adaptive-dls']['rms_m']<=1.1*groups['far']['pinv']['rms_m']+1e-5))
    (out/'results.json').write_text(json.dumps(result,indent=2)+'\n')
    comparison(groups,out/'pareto.png')
    return result

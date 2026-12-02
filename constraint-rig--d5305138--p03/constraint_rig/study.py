"""Reproduce the matrix fixed in docs/protocol.md."""
import csv
import json
from pathlib import Path
from functools import lru_cache
import numpy as np
from .model import Rig
from .solver import simulate
from .chart import reference

COORD=('bx','by','cx','cy')
VEL=('vbx','vby','vcx','vcy')


def vector(row,keys):
    return np.array([row[k] for k in keys],dtype=float)


def write_csv(path,rows):
    keys=list(dict.fromkeys(k for row in rows for k in row))
    with Path(path).open('w',newline='') as file:
        writer=csv.DictWriter(file,fieldnames=keys)
        writer.writeheader()
        writer.writerows(rows)


def dump(path,value):
    Path(path).write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')


@lru_cache(maxsize=32)
def oracle(sign,drive,pivot,lengths,angle):
    r=Rig(sign=sign,drive=drive,pivot=pivot,lengths=lengths,angle=angle)
    args=(r.anchor,r.pivot,r.lengths,r.masses,r.angle,r.speed,r.sign,r.force,[0,r.duration])
    p=reference(*args)[-1,:4]
    tighter=reference(*args,rtol=2e-13,atol=2e-15)[-1,:4]
    return p,float(np.linalg.norm(p-tighter))


def cell(r,method):
    rows,info=simulate(r,method)
    item=dict(sign=r.sign,drive=r.drive,steps=r.steps,tolerance=r.tolerance,**info)
    for key in ('length_m','radial_m_s','balance_J','gram_cond'):
        item['max_'+key]=max((abs(s[key]) for s in rows),default=None)
    item['endpoint_m']=None
    try:
        target,gap=oracle(r.sign,r.drive,r.pivot,r.lengths,r.angle)
        item.update(oracle_status='ok',oracle_gap_m=gap)
        if info['status']=='ok':
            item['endpoint_m']=float(np.linalg.norm(target-vector(rows[-1],COORD)))
    except ValueError as exc:
        item['oracle_status']=str(exc)
    return item,rows


def run_study(out):
    out=Path(out)
    out.mkdir(parents=True,exist_ok=True)
    fixed,matched,stress,h1,front=[],[],[],[],[]
    cases=[(-1,0.),(1,0.),(1,2.)]
    for sign,drive in cases:
        for n in (10,20,40):
            for method in ('rattle','rk4'):
                pair=[]
                for tol in (1e-8,1e-12):
                    item,_=cell(Rig(sign=sign,drive=drive,steps=n,tolerance=tol),method)
                    fixed.append(item)
                    pair.append(item)
                if method=='rattle' and not drive:
                    loose,tight=pair
                    valid=all(i['status']=='ok' and i['oracle_status']=='ok' for i in pair)
                    def ratio(key):
                        return loose[key]/tight[key] if valid and tight[key] else None
                    length,endpoint=ratio('max_length_m'),ratio('endpoint_m')
                    h1.append(dict(sign=sign,steps=n,residual_ratio=length,endpoint_ratio=endpoint,
                                   passed=bool(length is not None and endpoint is not None and length>=1000 and endpoint<2)))
    for sign in (-1,1):
        for n in (10,20,40):
            for method in ('rattle','rk4'):
                r=Rig(sign=sign,steps=n*(2 if method=='rattle' else 1))
                item,rows=cell(r,method)
                item.update(paired_rk_steps=n,return_norm_m=None)
                if item['status']=='ok':
                    reverse,info=simulate(r,method,(vector(rows[-1],COORD),-vector(rows[-1],VEL)))
                    item.update({'reverse_'+k:v for k,v in info.items()})
                    item['total_force']=item['force']+info['force']
                    if info['status']=='ok':
                        dp=vector(reverse[-1],COORD)-vector(rows[0],COORD)
                        dv=vector(reverse[-1],VEL)+vector(rows[0],VEL)
                        item['return_norm_m']=float(np.linalg.norm(np.r_[dp,dv]))
                matched.append(item)
    for eps in (1e-2,1e-5,0.):
        for method in ('rattle','rk4'):
            r=Rig(pivot=(3-eps,0.),lengths=(1.,1.,1.),angle=0.,steps=20)
            item,rows=cell(r,method)
            item['epsilon_m']=eps
            stress.append(item)
            if rows:
                write_csv(out/f'stress-{eps:g}-{method}.csv',rows)
    for sign,drive in cases:
        items=[i for i in fixed if i['sign']==sign and i['drive']==drive and i['endpoint_m'] is not None]
        for i in items:
            if not any(j['cost']<=i['cost'] and j['endpoint_m']<=i['endpoint_m'] and
                       (j['cost']<i['cost'] or j['endpoint_m']<i['endpoint_m']) for j in items):
                front.append(i)
    for name,rows in [('fixed',fixed),('matched',matched),('stress',stress),('h1',h1),('frontier',front)]:
        write_csv(out/(name+'.csv'),rows)
    med={}
    for method in ('rattle','rk4'):
        vals=[i['return_norm_m'] for i in matched if i['method']==method]
        med[method]=float(np.median(vals)) if all(v is not None for v in vals) else None
    result=dict(h1_all_pairs_pass=all(i['passed'] for i in h1),h1_pass_count=sum(i['passed'] for i in h1),
                h2_medians_m=med,h2_supported=all(v is not None for v in med.values()) and med['rattle']<med['rk4'],
                failures={k:sum(i['status']!='ok' or i.get('reverse_status','ok')!='ok' for i in items)
                          for k,items in [('fixed',fixed),('matched',matched),('stress',stress)]},
                max_regular_oracle_gap_m=max(i['oracle_gap_m'] for i in fixed))
    dump(out/'results.json',result)
    from .visual import cost_plot
    cost_plot(fixed,front,out/'cost.png')
    return result

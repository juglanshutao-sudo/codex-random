"""Regular-grid composition and fixed-branch stress study (protocol-v3.md)."""
from pathlib import Path
from time import perf_counter
import math
import numpy as np
from .solver import simulate
from .model import Rig
from .study import oracle,vector,COORD,VEL,write_csv,dump

METHOD_COST = {'rattle':2,'rk4':4,'triple':6}
CASES = ((-1,0.),(1,0.),(1,2.))
BUDGETS = (120,240,480,960)


def measure(rig,method,target,gap,out,keep):
    start=perf_counter()
    rows,info=simulate(rig,method,audit=True)
    elapsed=perf_counter()-start
    record=dict(sign=rig.sign,drive=rig.drive,tolerance=rig.tolerance,steps=rig.steps,
                requested_force=rig.steps*METHOD_COST[method],**info)
    for name in ('balance_J','length_m','radial_m_s'):
        record['max_'+name]=max((abs(row[name]) for row in rows),default=None)
    record.update(endpoint_m=None,angle_rad=None,oracle_gap_m=gap,resolved=False,
                  return_norm_m=None,mirrored_max_phase_m=None)
    if info['status']!='ok':
        return record,elapsed
    q,v=vector(rows[-1],COORD),vector(rows[-1],VEL)
    endpoint=float(np.linalg.norm(q-target))
    b=q[:2]-rig.anchor
    ref_b=target[:2]-rig.anchor
    angle=abs(math.atan2(b[0]*ref_b[1]-b[1]*ref_b[0],b@ref_b))
    record.update(endpoint_m=endpoint,angle_rad=angle,resolved=bool(endpoint>10*gap))
    back,reverse=simulate(rig,method,(q,v),backward=True,audit=True)
    record.update({'reverse_'+k:value for k,value in reverse.items()})
    if reverse['status']=='ok':
        errors=[float(np.linalg.norm(vector(forward,COORD+VEL)-vector(reverse_row,COORD+VEL)))
                for forward,reverse_row in zip(reversed(rows),back)]
        record.update(return_norm_m=errors[-1],mirrored_max_phase_m=max(errors))
    if keep:
        write_csv(out/f'{method}-forward.csv',rows)
        write_csv(out/f'{method}-backward.csv',back)
    return record,elapsed


def run(out):
    out=Path(out)
    out.mkdir(parents=True,exist_ok=True)
    cells,timings,orders,stress=[],[],[],[]
    for sign,drive in CASES:
        base=Rig(sign=sign,drive=drive)
        target,gap=oracle(sign,drive,base.pivot,base.lengths,base.angle)
        for tol in (1e-12,1e-8):
            for method,cost in METHOD_COST.items():
                prev=None
                for budget in BUDGETS:
                    rig=Rig(sign=sign,drive=drive,tolerance=tol,steps=budget//cost)
                    keep=bool(drive and tol==1e-12 and budget==120)
                    item,elapsed=measure(rig,method,target,gap,out,keep)
                    cells.append(item)
                    timings.append(dict(sign=sign,drive=drive,tolerance=tol,method=method,
                                        requested_force=budget,elapsed_simulation_s=elapsed))
                    if prev:
                        both=prev['resolved'] and item['resolved']
                        order=math.log2(prev['endpoint_m']/item['endpoint_m']) if both else None
                        orders.append(dict(sign=sign,drive=drive,tolerance=tol,method=method,
                                           fine_budget=budget,resolved=both,order=order))
                    prev=item
    for eps in (1e-2,1e-5,0.):
        rig=Rig(pivot=(3-eps,0.),lengths=(1.,1.,1.),angle=0.,steps=20)
        for method in METHOD_COST:
            rows,info=simulate(rig,method,audit=True)
            stress.append(dict(epsilon_m=eps,**info))
            if rows:
                write_csv(out/f'stress-{eps:g}-{method}.csv',rows)
    for name,data in [('regular',cells),('timings',timings),('orders',orders),('stress',stress)]:
        write_csv(out/(name+'.csv'),data)
    tight=[i for i in cells if i['tolerance']==1e-12]
    pairs=[]
    finest=[]
    for sign,drive in CASES:
        selected=[i for i in tight if i['sign']==sign and i['drive']==drive]
        for budget in BUDGETS:
            group={i['method']:i for i in selected if i['requested_force']==budget}
            good=all(i['status']=='ok' and i.get('reverse_status')=='ok' for i in group.values())
            triple=group['triple']['endpoint_m']
            pairs.append(dict(sign=sign,drive=drive,budget=budget,valid=good,
                              rattle_to_triple=group['rattle']['endpoint_m']/triple if good and triple else None,
                              rk4_to_triple=group['rk4']['endpoint_m']/triple if good and triple else None))
        slopes=[i for i in orders if i['sign']==sign and i['drive']==drive and i['tolerance']==1e-12
                and i['method']=='triple' and i['resolved']]
        finest.append(slopes[-1]['order'] if slopes else None)
    write_csv(out/'pairs.csv',pairs)
    regular_failures=sum(i['status']!='ok' or i.get('reverse_status')!='ok' for i in cells)
    result=dict(regular_cases=len(cells),failed_regular=regular_failures,
                failed_stress=sum(i['status']!='ok' for i in stress),tight_composition_orders=finest,
                order_supported=not regular_failures and all(p is not None and 3.5<=p<=4.5 for p in finest),
                tight_rattle_improved=sum(i['valid'] and i['rattle_to_triple']>1 for i in pairs),
                tight_rk4_improved=sum(i['valid'] and i['rk4_to_triple']>1 for i in pairs))
    dump(out/'results.json',result)
    from .visual import composition_plot
    composition_plot(tight,out/'convergence.png')
    return result

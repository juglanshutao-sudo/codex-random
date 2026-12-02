"""Frozen equal-budget study; independent oracle supplies complete small-case truth."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from datetime import datetime,timezone
from fractions import Fraction
import csv
import json
import math
from time import perf_counter
from wrench_fixture.model import Design,write_json
from wrench_fixture import solver,certified
from wrench_fixture.replay import verify_domain
from oracle import slice_vertices,convex_hull,area,directed_distance2,distance_n


def simple(contacts,name):
    return Design.from_dict({'schema_version':1,'name':name,'units':{'position':'m','force':'N','moment':'N*m'},
        'contacts':contacts,'load_cases':[{'id':'case','wrench':[0,0,0]}]})


def cases():
    jaws=Design.load(ROOT/'examples/opposed_jaws.json');bench=Design.load(ROOT/'examples/bench_fixture.json')
    rectangle=simple([{'id':'x','position':[0,0],'normal':[1,0],'mu':0,'normal_cap':10},
                      {'id':'y','position':[0,0],'normal':[0,1],'mu':0,'normal_cap':20}],'Orthogonal rectangle')
    angle=.31;cs,sn=math.cos(angle),math.sin(angle)
    data=jaws.to_dict();data['name']='Thin rotated jaws';data['load_cases']=[{'id':'case','wrench':[0,0,0],'tolerance':[0,0,0]}]
    for c in data['contacts']:
        x,y=c['position'];nx,ny=c['normal'];c['position']=[cs*x-sn*y,sn*x+cs*y];c['normal']=[cs*nx-sn*ny,sn*nx+cs*ny];c['mu']=.015
    thin=Design.from_dict(data)
    segment=simple([{'id':'diagonal','position':[0,0],'normal':[1,1],'mu':0,'normal_cap':10}],'Diagonal segment')
    entries=[('opposed_zero',jaws,0,[8,16,32]),('opposed_torque',jaws,.8,[8,16,32]),('rectangle',rectangle,0,[8,16,32]),
        ('bench',bench,3.2,[8,16,32]),('thin_rotated',thin,0,[8,16,32]),('segment',segment,0,[8]),
        ('disabled_point',jaws.edited(disable=['left','right']),0,[8]),('outside_moment',jaws,2.1,[8])]
    result=[]
    for name,design,moment,budgets in entries:
        data=design.to_dict();data['load_cases']=[{'id':'slice','wrench':[0,0,moment],'tolerance':[0,0,0]}]
        result.append((name,Design.from_dict(data),moment,budgets))
    return result


def run():
    out=ROOT/'v3/evidence/study';out.mkdir(parents=True,exist_ok=True);records=[]
    started=datetime.now(timezone.utc).isoformat()
    for name,design,moment,budgets in cases():
        design.save(ROOT/f'v3/examples/{name}.json');truth=slice_vertices(design.to_dict(),moment);poly=truth['vertices']
        write_json(out/f'{name}-oracle.json',{**truth,'vertices':[[str(x) for x in p] for p in poly],'area':str(truth['area']),
            'design_sha256':design.digest,'moment_nm':moment,'method':'independent product-triangle vertex and edge enumeration'})
        for budget in budgets:
            base_count=[0];original=solver._lp
            def counted(*args,**kwargs):base_count[0]+=1;return original(*args,**kwargs)
            solver._lp=counted;t=perf_counter()
            try:baseline=solver.force_domain(design,moment,budget)
            finally:solver._lp=original
            elapsed=perf_counter()-t;bp=convex_hull([tuple(Fraction.from_float(float(x)) for x in p) for p in baseline['vertices']])
            write_json(out/f'{name}-{budget}-fixed.json',baseline)
            records.append({'case':name,'budget':budget,'method':'V1 fixed angles','actual_lp_calls':base_count[0],'seconds':elapsed,
                'oracle_area_n2':float(truth['area']),'inner_area_n2':float(area(bp)),'missed_area_n2':float(truth['area']-area(bp)),
                'worst_missing_distance_n':distance_n(poly,bp),'outside_oracle_distance_n':distance_n(bp,poly),
                'certified_distance_n':None,'status':baseline['status'],'exact_candidates':0,'replay_seconds':None})
            calls=[0];original_lp=certified.linprog
            def counted_v3(*args,**kwargs):calls[0]+=1;return original_lp(*args,**kwargs)
            certified.linprog=counted_v3;t=perf_counter()
            try:new=certified.adaptive_domain(design,moment,tolerance=.05,budget=budget)
            finally:certified.linprog=original_lp
            elapsed=perf_counter()-t
            if calls[0]!=new['lp_calls']:raise RuntimeError('actual LP count disagrees with certificate')
            t=perf_counter();audit=verify_domain(design,new);replay_seconds=perf_counter()-t
            if not audit['passed']:raise RuntimeError(audit)
            inside=[tuple(map(Fraction,p)) for p in new['inner_vertices_exact']];outside=[tuple(map(Fraction,p)) for p in new['outer_vertices_exact']]
            if poly:
                if directed_distance2(inside,poly)!=0 or directed_distance2(poly,outside)!=0:raise RuntimeError('independent oracle disproves enclosure')
            elif new['status']!='empty':raise RuntimeError('empty oracle disagreement')
            write_json(out/f'{name}-{budget}-adaptive.json',new);write_json(out/f'{name}-{budget}-replay.json',audit)
            records.append({'case':name,'budget':budget,'method':'V3 adaptive','actual_lp_calls':calls[0],'seconds':elapsed,
                'oracle_area_n2':float(truth['area']),'inner_area_n2':float(area(inside)),'missed_area_n2':float(truth['area']-area(inside)),
                'worst_missing_distance_n':distance_n(poly,inside),'outside_oracle_distance_n':distance_n(inside,poly),
                'certified_distance_n':new['hausdorff_upper_n'],'status':new['status'],'exact_candidates':new['exact_candidates_checked'],'replay_seconds':replay_seconds})
            print(name,budget,'fixed gap',records[-2]['worst_missing_distance_n'],'adaptive gap',records[-1]['worst_missing_distance_n'],new['status'],flush=True)
    write_json(ROOT/'v3/evidence/study.json',{'started_utc':started,'completed_utc':datetime.now(timezone.utc).isoformat(),
        'protocol':'v3/docs/design.md','budget_semantics':'same maximum LP queries; actual early stopping and costs disclosed',
        'oracle':'v3/oracle.py; no production imports, no LP','records':records})
    with (ROOT/'v3/evidence/study.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(records[0]));w.writeheader();w.writerows(records)
    return records


if __name__=='__main__':run()

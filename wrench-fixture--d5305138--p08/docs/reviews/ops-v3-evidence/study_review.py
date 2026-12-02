"""Fresh equal-budget rerun with reviewer active-basis truth, not owner oracle."""
from pathlib import Path
from fractions import Fraction as F
from datetime import datetime, timezone
from time import perf_counter
import json, math, os, sys
from exact_oracle import exact_slice, hull, area, distance2, validate_exact

E = Path(__file__).resolve().parent
R = Path(os.environ.get('P08_RUNTIME', str(E/'frozen-runtime')))
sys.path.insert(0,str(R))
from wrench_fixture.model import Design
from wrench_fixture import solver, certified
from wrench_fixture.replay import verify_domain

def dump(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, allow_nan=False)+'\n')

def directed(a,b):
    if not a:return 0.
    if not b:return None
    return math.sqrt(float(max(distance2(p,b) for p in a)))

started = datetime.now(timezone.utc).isoformat(); rows=[]; outputs=E/'study-rerun'
cases=['opposed_zero','opposed_torque','rectangle','bench','thin_rotated','segment','disabled_point','outside_moment']
for name in cases:
    design=Design.load(E/'frozen-study'/(name+'.json')); moment=design.load_cases[0].wrench[2]
    truth, stats = exact_slice(design.to_dict(), moment)
    dump(outputs/(name+'-independent-truth.json'), dict(vertices=[[str(x) for x in p] for p in truth],
        area_exact=str(area(truth)), statistics=stats, method='reviewer active-constraint basis enumeration'))
    budgets=[8,16,32] if name in cases[:5] else [8]
    for budget in budgets:
        for method in ('V1 fixed','V3 exact adaptive'):
            calls=[0]
            if method=='V1 fixed':
                original=solver._lp
                def count(*a, **kw):calls[0]+=1;return original(*a, **kw)
                solver._lp=count; t=perf_counter()
                try:result=solver.force_domain(design,moment,budget)
                finally:solver._lp=original
                seconds=perf_counter()-t
                poly=hull([tuple(F.from_float(float(x)) for x in p) for p in result['vertices']])
                proven=None; replay_seconds=None
            else:
                original=certified.linprog
                def count(*a, **kw):calls[0]+=1;return original(*a, **kw)
                certified.linprog=count;t=perf_counter()
                try:result=certified.adaptive_domain(design,moment,budget=budget,tolerance=.05)
                finally:certified.linprog=original
                seconds=perf_counter()-t
                assert calls[0]==result['lp_calls']<=budget
                validate_exact(design.to_dict(),moment,result,truth)
                poly=[tuple(map(F,p)) for p in result['inner_vertices_exact']]
                t=perf_counter();audit=verify_domain(design,result);replay_seconds=perf_counter()-t
                assert audit['passed'];proven=result['hausdorff_upper_n']
            dump(outputs/(name+'-'+str(budget)+'-'+method.split()[0]+'.json'),result)
            rows.append(dict(case=name,budget=budget,method=method,queries=calls[0],status=result['status'],
                seconds=seconds,replay_seconds=replay_seconds,true_area_exact=str(area(truth)),
                missing_area_exact=str(area(truth)-area(poly)),missing_distance_n=directed(truth,poly),
                outside_distance_n=directed(poly,truth),certified_distance_n=proven))
    dump(E/'study-rerun.json',dict(started_utc=started,records=rows))

# Maximum documented contact count still has an independent closed form.
data=dict(schema_version=1,name='64 origin contacts',units=dict(position='m',force='N',moment='N*m'),
    contacts=[dict(id='c'+str(i),position=[0,0],normal=[1,0] if i%2 else [0,1],mu=0,normal_cap=1) for i in range(64)],
    load_cases=[dict(id='zero',wrench=[0,0,0])])
design=Design.from_dict(data); report=certified.adaptive_domain(design,0,budget=8,tolerance=0)
assert report['status']=='target_met' and F(report['area_inner_exact'])==1024
expected=hull([(F(-32),F(-32)),(F(-32),F(0)),(F(0),F(-32)),(F(0),F(0))])
assert hull([tuple(map(F,p)) for p in report['inner_vertices_exact']])==expected
assert verify_domain(design,report)['passed']
dump(outputs/'64-contact-design.json',design.to_dict());dump(outputs/'64-contact-certificate.json',report)

negatives=[x for x in rows if x['method']=='V1 fixed' and F(x['missing_area_exact'])<0]
summary=dict(reviewer='/root/review_ops',implementation_participation=False,source_runtime=str(R),
    started_utc=started,completed_utc=datetime.now(timezone.utc).isoformat(),
    pairs=len(rows)//2,retained_rows=len(rows),baseline_first_one_pass_not_confidence_intervals=True,
    reviewer_independent_truth=True,negative_signed_area_rows=negatives,
    max_contact_analytic_oracle=True,outcome='pass')
dump(E/'study-rerun.json',dict(**summary,records=rows));dump(E/'study-rerun-summary.json',summary)
print(json.dumps(summary,indent=2))

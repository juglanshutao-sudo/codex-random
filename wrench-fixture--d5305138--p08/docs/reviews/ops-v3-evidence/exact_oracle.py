"""Independent active-constraint vertex enumeration, separate from support/edge oracles."""
from pathlib import Path
from fractions import Fraction as F
from itertools import combinations
from functools import cmp_to_key
from datetime import datetime,timezone
import json,math,sys,os,random,copy,time

E=Path(__file__).resolve().parent
R=Path(os.environ.get('P08_RUNTIME',str(E/'frozen-runtime')))
sys.path.insert(0,str(R))
from wrench_fixture.model import Design
from wrench_fixture.certified import adaptive_domain
from wrench_fixture.replay import verify_domain

def q(x):return F.from_float(float(x))
def dot(a,b):return sum((x*y for x,y in zip(a,b)),F(0))
def cross(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
def hull(points):
    """Graham polar-angle scan with exact orientation, unlike producer/replayer."""
    pts=set(points)
    if len(pts)<2:return list(pts)
    anchor=min(pts,key=lambda p:(p[1],p[0]));pts.remove(anchor)
    def order(a,b):
        s=cross(anchor,a,b)
        if s:return -1 if s>0 else 1
        da=sum((x-y)**2 for x,y in zip(a,anchor));db=sum((x-y)**2 for x,y in zip(b,anchor))
        return (da>db)-(da<db)
    stack=[anchor]
    for p in sorted(pts,key=cmp_to_key(order)):
        while len(stack)>1 and cross(stack[-2],stack[-1],p)<=0:stack.pop()
        stack.append(p)
    start=min(range(len(stack)),key=stack.__getitem__)
    return stack[start:]+stack[:start]
def area(poly):
    return abs(sum((a[0]*b[1]-a[1]*b[0] for a,b in zip(poly,poly[1:]+poly[:1])),F(0)))/2 if len(poly)>2 else F(0)
def distance2(p,poly):
    assert poly
    if len(poly)==1:return sum((x-y)**2 for x,y in zip(p,poly[0]))
    if len(poly)>2 and all(cross(a,b,p)>=0 for a,b in zip(poly,poly[1:]+poly[:1])):return F(0)
    distances=[]
    for a,b in zip(poly,poly[1:]+poly[:1]):
        v=(b[0]-a[0],b[1]-a[1]);z=(p[0]-a[0],p[1]-a[1]);n=dot(v,v)
        if n==0:continue
        t=max(F(0),min(F(1),dot(z,v)/n));nearest=tuple(a[i]+t*v[i] for i in range(2))
        distances.append(sum((x-y)**2 for x,y in zip(p,nearest)))
    return min(distances)
def gaussian(equations,rhs):
    n=len(rhs);a=[list(row)+[value] for row,value in zip(equations,rhs)]
    for col in range(n):
        pivot=next((i for i in range(col,n) if a[i][col]),None)
        if pivot is None:return None
        a[col],a[pivot]=a[pivot],a[col];v=a[col][col];a[col]=[x/v for x in a[col]]
        for i in range(n):
            if i!=col and a[i][col]:
                v=a[i][col];a[i]=[x-v*y for x,y in zip(a[i],a[col])]
    return [row[-1] for row in a]
def matrix(data):
    origin=list(map(q,data['reference_origin']));cols=[];caps=[]
    for c in data['contacts']:
        x,y=map(q,c['position']);x-=origin[0];y-=origin[1]
        nx,ny=map(q,c['normal']);mu=q(c['mu'])
        caps.append(q(c['normal_cap']) if c['enabled'] else F(0))
        for tangential in (-mu,mu):
            fx=nx-tangential*ny;fy=ny+tangential*nx
            cols.append((fx,fy,x*fy-y*fx))
    return cols,caps
def exact_slice(data,tau):
    """Basic feasible solutions of lambda>=0, pair sums<=caps, M lambda=-tau."""
    cols,caps=matrix(data);n=len(cols);m=[v[2] for v in cols];b=-q(tau)
    fixed=[];rhs=[]
    if any(m):fixed=[m];rhs=[b]
    elif b:return [],dict(bases=0,feasible_bases=0)
    rows=[];bounds=[]
    for j in range(n):
        v=[F(0)]*n;v[j]=F(1);rows.append(v);bounds.append(F(0))
    for i,cap in enumerate(caps):
        v=[F(0)]*n;v[2*i]=v[2*i+1]=F(1);rows.append(v);bounds.append(cap)
    points=[];basis_count=feasible_count=0
    for active in combinations(range(len(rows)),n-len(fixed)):
        basis_count+=1
        x=gaussian(fixed+[rows[j] for j in active],rhs+[bounds[j] for j in active])
        if x is None or min(x)<0 or any(x[2*i]+x[2*i+1]>cap for i,cap in enumerate(caps)):continue
        assert dot(m,x)==b
        feasible_count+=1;points.append(tuple(-sum((x[j]*cols[j][axis] for j in range(n)),F(0)) for axis in (0,1)))
    return hull(points),dict(bases=basis_count,feasible_bases=feasible_count)
def allocation(data,encoded,tau):
    cols,caps=matrix(data);x=[F(v) for pair in encoded for v in pair]
    assert len(x)==len(cols) and min(x)>=0
    assert all(x[2*i]+x[2*i+1]<=cap for i,cap in enumerate(caps))
    wrench=tuple(sum((x[j]*cols[j][axis] for j in range(len(x))),F(0)) for axis in range(3))
    assert wrench[2]==-q(tau)
    return (-wrench[0],-wrench[1])
def validate_exact(data,tau,report,truth):
    cols,caps=matrix(data)
    if not truth:
        assert report['status']=='empty' and report['query_count']==0
        return dict(empty=True,support_checks=0)
    assert report['status']!='empty'
    seed=allocation(data,report['seed_coefficients_exact'],tau)
    assert seed==tuple(map(F,report['seed_point_exact']))
    checks=[]
    for s in report['samples']:
        u=tuple(map(F,s['direction_exact']));point=allocation(data,s['coefficients_exact'],tau)
        expected=max(dot(u,p) for p in truth)
        assert point==tuple(map(F,s['point_exact']))
        assert dot(u,point)==F(s['support_exact'])==expected
        multiplier=F(s['multiplier_exact']);upper=-multiplier*q(tau)
        for i,cap in enumerate(caps):
            upper+=cap*max(F(0),*[-dot(u,cols[j][:2])-multiplier*cols[j][2] for j in (2*i,2*i+1)])
        assert upper==expected
        checks.append(dict(direction=list(map(str,u)),expected=str(expected),support=str(s['support_exact'])))
    inner=[tuple(map(F,p)) for p in report['inner_vertices_exact']];outer=[tuple(map(F,p)) for p in report['outer_vertices_exact']]
    assert all(distance2(p,truth)==0 for p in inner)
    assert all(distance2(p,outer)==0 for p in truth)
    assert area(inner)==F(report['area_inner_exact'])<=area(truth)<=F(report['area_outer_exact'])==area(outer)
    actual=max(distance2(p,inner) for p in truth)
    enclosure=max(distance2(p,inner) for p in outer)
    assert actual<=enclosure==F(report['hausdorff_squared_upper_exact'])
    assert q(report['hausdorff_upper_n'])**2>=enclosure
    if report['hausdorff_upper_n']>0:assert q(math.nextafter(report['hausdorff_upper_n'],-math.inf))**2<enclosure
    assert report['target_met']==(enclosure<=q(report['tolerance_n'])**2)
    return dict(empty=False,oracle_area_exact=str(area(truth)),actual_error_squared_exact=str(actual),
                certified_error_squared_exact=str(enclosure),support_checks=len(checks),checks=checks)
def fixture(name,contacts,tau=0,origin=(0,0)):
    return Design.from_dict(dict(schema_version=1,name=name,units=dict(position='m',force='N',moment='N*m'),
        reference_origin=list(origin),contacts=contacts,load_cases=[dict(id='load',wrench=[0,0,tau])]))
def contact(id,pos,n,mu,cap,enabled=True):return dict(id=id,position=pos,normal=n,mu=mu,normal_cap=cap,enabled=enabled)
def fixtures():
    jaws=[contact('left',[-.125,0],[1,0],.5,40),contact('right',[.125,0],[-1,0],.5,40)]
    records=[(fixture('diamond',jaws),0),(fixture('nonzero-moment',jaws),1.25),
             (fixture('endpoint',jaws),5),(fixture('one-ulp-outside',jaws),math.nextafter(5,math.inf)),
             (fixture('one-ulp-inside',jaws),math.nextafter(5,-math.inf)),
             (fixture('rectangle',[contact('x',[0,0],[1,0],0,10),contact('y',[0,0],[0,1],0,20)]),0),
             (fixture('diagonal',[contact('d',[0,0],[3,4],0,7)]),0),
             (fixture('disabled',[dict(c,enabled=False) for c in jaws]),0),
             (fixture('disabled-outside',[dict(c,enabled=False) for c in jaws]),1e-300),
             (fixture('asymmetric',[contact('left',[-.05,0],[1,0],.3,25),contact('right',[.08,0],[-1,0],.7,45)]),.35)]
    angle=.37;c,s=math.cos(angle),math.sin(angle);rotated=copy.deepcopy(jaws)
    for item in rotated:
        for field in ('position','normal'):
            x,y=item[field];item[field]=[c*x-s*y,s*x+c*y]
    records.append((fixture('rotated',rotated),.5))
    shifted=[dict(c,position=[c['position'][0]+.5,c['position'][1]-.25]) for c in jaws]
    records.append((fixture('translated-frame',shifted,origin=(.5,-.25)),1.25))
    records.append((fixture('origin-shear',jaws,origin=(.125,0)),3.5))
    records.append((fixture('bad-scaling',[contact('left',[-1e-12,0],[1,0],1e-10,1e12),contact('right',[1e-12,0],[-1,0],1e-10,1e12)]),7e-11))
    records.append((Design.load(R/'examples/bench_fixture.json'),3.2))
    rng=random.Random(8082026)
    normals=[(1,0),(-1,0),(0,1),(0,-1)]
    for k in range(8):
        contacts=[contact('c'+str(i),[rng.randrange(-2,3)/4,rng.randrange(-2,3)/4],rng.choice(normals),rng.choice([0,.25,.5,.75]),rng.randrange(1,21)) for i in range(1+k%3)]
        d=fixture('independent-'+str(k),contacts)
        cols,caps=matrix(d.to_dict());lo=sum(min(F(0),caps[i]*cols[2*i][2],caps[i]*cols[2*i+1][2]) for i in range(len(caps)))
        hi=sum(max(F(0),caps[i]*cols[2*i][2],caps[i]*cols[2*i+1][2]) for i in range(len(caps)))
        records.append((d,float(-(lo+hi)/4)))
    return records

def run():
    started=datetime.now(timezone.utc).isoformat();matrix_results=[];count=0;total_bases=0;total_checks=0
    directory=E/'exact-certificates';directory.mkdir(exist_ok=True)
    for case,(d,tau) in enumerate(fixtures()):
        data=d.to_dict();truth,stats=exact_slice(data,tau);total_bases+=stats['bases'];runs=[]
        for budget in (1,8,32):
            before=time.perf_counter();report=adaptive_domain(d,tau,tolerance=0 if d.name in {'diamond','rectangle','endpoint','disabled'} else 1e-8,budget=budget)
            independent=validate_exact(data,tau,report,truth);audit=verify_domain(d,report);assert audit['passed'],audit
            name=f'case-{case:02d}-budget-{budget}.json';(directory/name).write_text(json.dumps(report,indent=2)+'\n')
            total_checks+=independent['support_checks'];count+=1
            runs.append(dict(budget=budget,status=report['status'],queries=report['query_count'],independent=independent,
                             replay=audit,wall_seconds=time.perf_counter()-before,certificate=name))
        matrix_results.append(dict(case=case,design=data,moment=tau,oracle_vertices_exact=[[str(v) for v in p] for p in truth],oracle_stats=stats,runs=runs))
    # Analytic and exact coordinate-frame requirements, separately from source checker.
    byname={x['design']['name']:x for x in matrix_results}
    assert byname['diamond']['runs'][-1]['independent']['oracle_area_exact']=='3200'
    assert byname['rectangle']['runs'][-1]['independent']['oracle_area_exact']=='200'
    assert len(byname['diagonal']['oracle_vertices_exact'])==2
    assert len(byname['endpoint']['oracle_vertices_exact'])==1
    assert byname['one-ulp-outside']['oracle_vertices_exact']==[]
    assert byname['translated-frame']['oracle_vertices_exact']==byname['nonzero-moment']['oracle_vertices_exact']
    jaw=d=fixture('origin point',[contact('left',[-.125,0],[1,0],.5,40),contact('right',[.125,0],[-1,0],.5,40)])
    original,_=exact_slice(jaw.to_dict(),1);sheared=[tuple(map(F,p)) for p in byname['origin-shear']['oracle_vertices_exact']]
    assert distance2((F(0),F(-20)),original)==0 and distance2((F(0),F(-20)),sheared)==0
    # Actual status-0 LP candidate error, independently compared to exact support.
    bad=next(x for x in matrix_results if x['design']['name']=='bad-scaling')
    bad_report=json.loads((directory/bad['runs'][-1]['certificate']).read_text())
    gaps=[(abs(float(F(s['lp']['candidate_support_difference_exact']))),s) for s in bad_report['samples'] if s['lp']['status']==0 and 'candidate_support_difference_exact' in s['lp']]
    maximum,sample=max(gaps,key=lambda x:x[0]);assert maximum>400
    summary=dict(reviewer='/root/review_ops',implementation_participation=False,source_runtime=str(R),started_utc=started,
       completed_utc=datetime.now(timezone.utc).isoformat(),cases=len(matrix_results),adaptive_runs=count,
       independent_active_bases=total_bases,independently_checked_supports=total_checks,
       largest_actual_highs_status0_support_difference_n=maximum,
       largest_gap_direction=sample['direction_exact'],bad_scaling_raw_moment_residual=sample['lp']['moment_residual_exact'],
       bad_scaling_raw_triangle_violation=sample['lp']['triangle_violation_exact'],outcome='pass')
    (E/'exact-oracle-matrix.json').write_text(json.dumps(matrix_results,indent=2)+'\n')
    (E/'exact-oracle-summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary,indent=2))
if __name__=='__main__':run()

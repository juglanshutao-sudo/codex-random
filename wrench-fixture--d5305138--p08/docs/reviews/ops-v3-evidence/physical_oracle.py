"""Independent opposed-jaw statics, finite capacities, ray and adjustable box checks."""
from pathlib import Path
from datetime import datetime,timezone
from fractions import Fraction as Q
import random,math,sys,os,json,itertools,copy
E=Path(__file__).resolve().parent;R=Path(os.environ.get('P08_RUNTIME',str(E/'frozen-runtime')));sys.path.insert(0,str(R))
from wrench_fixture.model import Design
from wrench_fixture.solver import solve,ray_capacity,robust_box,force_closure
def q(x):return Q.from_float(float(x))
def fixture(a,b,ml,mr,cl,cr):
 return Design.from_dict(dict(schema_version=1,name='independent statics',units=dict(position='m',force='N',moment='N*m'),contacts=[dict(id='left',position=[-a,0],normal=[1,0],mu=ml,normal_cap=cl),dict(id='right',position=[b,0],normal=[-1,0],mu=mr,normal_cap=cr)],load_cases=[dict(id='test',wrench=[0,0,0])]))
def expected(a,b,ml,mr,cl,cr,w):
 a,b,ml,mr,cl,cr=map(q,(a,b,ml,mr,cl,cr));fx,fy,t=map(q,w)
 tl=(t-b*fy)/(a+b);tr=(-t-a*fy)/(a+b)
 if (ml==0 and tl) or (mr==0 and tr):return dict(feasible=False,normal=None,alpha=0,left_t=str(tl),right_t=str(tr))
 nl=max(Q(0),-fx,abs(tl)/ml if ml else Q(0),(abs(tr)/mr if mr else Q(0))-fx);nr=nl+fx
 ratios=[c/n for c,n in ((cl,nl),(cr,nr)) if n]
 return dict(feasible=nl<=cl and nr<=cr,normal=float(nl+nr),alpha=float(min(ratios)) if ratios else None,left_t=str(tl),right_t=str(tr))
def allocation(design,w,rows):
 contacts={c.id:c for c in design.contacts};tot=[0.,0.,0.]
 assert len(rows)==len(contacts) and len({r['id'] for r in rows})==len(rows)
 for row in rows:
  c=contacts[row['id']];fx,fy=row['force_n'];nx,ny=c.normal;normal=nx*fx+ny*fy;tangent=nx*fy-ny*fx
  assert normal>=-1e-7 and abs(tangent)<=c.mu*normal+1e-7 and normal<=c.normal_cap+1e-7
  if not c.available:assert abs(fx)+abs(fy)<1e-7
  rx,ry=c.position[0]-design.reference_origin[0],c.position[1]-design.reference_origin[1]
  tot[0]+=fx;tot[1]+=fy;tot[2]+=rx*fy-ry*fx
 assert max(abs(a+b) for a,b in zip(tot,w))<1e-7,(tot,w)
def witness(design,w,out):
 y=list(map(q,out['witness']['covector']));support=Q(0)
 for c in design.contacts:
  nx,ny=map(q,c.normal);mu=q(c.mu);rx=q(c.position[0])-q(design.reference_origin[0]);ry=q(c.position[1])-q(design.reference_origin[1])
  terms=[]
  for sign in (-1,1):
   fx,fy=nx-sign*mu*ny,ny+sign*mu*nx;terms.append(y[0]*fx+y[1]*fy+y[2]*(rx*fy-ry*fx))
  if c.available:support+=q(c.normal_cap)*max(Q(0),*terms)
 target=-sum((a*b for a,b in zip(map(q,w),y)),Q(0));assert target>support
 return dict(exact_target=str(target),exact_support=str(support),exact_gap=str(target-support))
def inequalities(a,b,ml,mr,cl,cr):
 a,b,ml,mr,cl,cr=map(q,(a,b,ml,mr,cl,cr));tl=(Q(0),-b/(a+b),1/(a+b));tr=(Q(0),-a/(a+b),-1/(a+b))
 rows=[((Q(1),Q(0),Q(0)),cr),((Q(-1),Q(0),Q(0)),cl)]
 for sign in (-1,1):
  rows.extend([((0,sign*tl[1],sign*tl[2]),ml*cl),((ml,sign*tl[1],sign*tl[2]),ml*cr),
               ((0,sign*tr[1],sign*tr[2]),mr*cr),((-mr,sign*tr[1],sign*tr[2]),mr*cl)])
 return rows
def run():
 started=datetime.now(timezone.utc).isoformat();rng=random.Random(80122026);rows=[];transforms=[];certs=0
 for i in range(120):
  a,b=rng.choice([.125,.25,.5]),rng.choice([.125,.25,.5]);ml,mr=rng.choice([0,.125,.25,.5,1]),rng.choice([0,.125,.25,.5,1]);cl,cr=rng.choice([10,20,40]),rng.choice([10,20,40])
  w=[rng.randrange(-20,21),rng.randrange(-50,51),rng.randrange(-16,17)/4]
  d=fixture(a,b,ml,mr,cl,cr);truth=expected(a,b,ml,mr,cl,cr,w);out=solve(d,w);proof=None
  if truth['feasible']:
   assert out['status']=='feasible' and math.isclose(out['total_normal_n'],truth['normal'],rel_tol=1e-9,abs_tol=1e-8),(truth,out)
   allocation(d,w,out['contacts'])
  else:
   assert out['status']=='infeasible_certified',(truth,out)
   proof=witness(d,w,out);certs+=1
  ray=ray_capacity(d,w)
  if truth['alpha'] is None:assert ray['status']=='unbounded'
  else:
   assert ray['verified'] and math.isclose(ray['factor'],truth['alpha'],rel_tol=1e-8,abs_tol=1e-8),(truth,ray)
   allocation(d,[ray['factor']*x for x in w],ray['boundary_allocation'])
  if i<12:
   data=d.to_dict();data['reference_origin']=[.5,-.25]
   for c in data['contacts']:
    x,y=c['position'];c['position']=[-y+.5,x-.25];nx,ny=c['normal'];c['normal']=[-ny,nx]
   rotated=Design.from_dict(data);neww=[-w[1],w[0],w[2]];other=solve(rotated,neww)
   assert other['status']==out['status']
   if truth['feasible']:
    assert math.isclose(other['total_normal_n'],out['total_normal_n'],abs_tol=1e-8);allocation(rotated,neww,other['contacts'])
   else:witness(rotated,neww,other)
   transforms.append(dict(case=i,design=data,wrench=neww,result=other))
  rows.append(dict(case=i,parameters=[a,b,ml,mr,cl,cr],wrench=w,truth=truth,result=out,ray=ray,independent_certificate=proof))
 boxes=[]
 for parms,w,width in [((.125,.125,.5,.5,40,40),(0,-20,0),(0,2,.1)),((.125,.25,.25,.5,20,35),(3,-4,.125),(1,2,.0625)),((.25,.5,.5,.25,40,30),(0,-5,.5),(2,3,.25)),((.125,.25,1,.5,25,40),(-4,-7,.25),(1,2,.125))]:
  d=fixture(*parms);constraints=inequalities(*parms);ratios=[]
  for normal,bound in constraints:
   slack=bound-sum(a*q(x) for a,x in zip(normal,w));assert slack>=0
   den=sum(abs(a)*q(x) for a,x in zip(normal,width))
   if den:ratios.append(slack/den)
  rho=min(ratios);out=robust_box(d,w,width)
  assert out['margin_verified'] and math.isclose(out['scale_margin'],float(rho),rel_tol=1e-8,abs_tol=1e-8),(rho,out)
  for v in out['margin_vertices']:allocation(d,v['wrench'],v['allocation'])
  for v in out['vertices']:
   feasible=all(sum(a*q(x) for a,x in zip(n,v['wrench']))<=b for n,b in constraints)
   assert (v['result']['status']=='feasible')==feasible
  boxes.append(dict(parameters=parms,wrench=w,width=width,independent_rho_exact=str(rho),result=out))
 # Independent unit/moment conversion and finite-capacity versus closure.
 d=fixture(.125,.25,.5,.75,40,35);data=d.to_dict();data['units']['position']='mm';data['units']['moment']='N*mm'
 for c in data['contacts']:c['position']=[1000*x for x in c['position']]
 data['load_cases'][0]['wrench']=[0,-12,750];millimeters=Design.from_dict(data)
 a=solve(d,[0,-12,.75]);b=solve(millimeters,millimeters.load_cases[0].wrench)
 assert a['status']==b['status']=='feasible' and math.isclose(a['total_normal_n'],b['total_normal_n'],abs_tol=1e-9)
 bench=Design.load(R/'examples/bench_fixture.json');closure=force_closure(bench);assert closure['force_closure']
 impossible=solve(bench,bench.case('overturn').wrench);assert impossible['status']=='infeasible_certified';witness(bench,bench.case('overturn').wrench,impossible)
 uplift=solve(bench,bench.case('uplift').wrench);box=robust_box(bench,bench.case('uplift').wrench,bench.case('uplift').tolerance)
 assert uplift['status']=='feasible' and box['requested_box_status']=='infeasible_certified'
 summary=dict(reviewer='/root/review_ops',implementation_participation=False,source_runtime=str(R),started_utc=started,completed_utc=datetime.now(timezone.utc).isoformat(),
  cases=len(rows),feasible=sum(x['truth']['feasible'] for x in rows),independently_verified_separation_certificates=certs,
  ray_oracles=len(rows),rotated_translated_cases=len(transforms),closed_form_box_oracles=len(boxes),unit_conversion=True,closure_is_not_capacity=True,nominal_is_not_robust=True,outcome='pass')
 (E/'physical-oracle.json').write_text(json.dumps(dict(summary=summary,cases=rows,transforms=transforms,boxes=boxes,closure=closure,finite_capacity_failure=impossible,nominal_uplift=uplift,robust_uplift=box),indent=2)+'\n')
 (E/'physical-oracle-summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary,indent=2))
if __name__=='__main__':run()

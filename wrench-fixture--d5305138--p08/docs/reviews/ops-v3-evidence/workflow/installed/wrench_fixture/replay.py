"""Independent exact certificate replay. Standard library only; no solver/support imports.

This is a checker of a supplied witness, not the adaptive algorithm. It uses
boundary-line intersections (not the producer's clipping) and a gift-wrap hull.
"""
from fractions import Fraction
import hashlib
from itertools import combinations
import json
import math
from pathlib import Path
import re


class CertificateError(ValueError):pass


def need(condition,message):
    if not condition:raise CertificateError(message)


def rational(value):
    need(isinstance(value,str) and len(value)<=8192,'rational field must be a bounded string')
    need(re.fullmatch(r'-?[0-9]+(?:/[1-9][0-9]*)?',value) is not None,'invalid rational encoding')
    a=Fraction(value)
    need(str(a)==value,'rational must be reduced and canonical')
    return a


def _f(value):return Fraction.from_float(float(value))
def _dot(a,b):return a[0]*b[0]+a[1]*b[1]
def _minus(a,b):return a[0]-b[0],a[1]-b[1]
def _turn(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
def _pair(value):
    need(isinstance(value,list) and len(value)==2,'expected rational pair')
    return tuple(rational(x) for x in value)


def _hull(points):
    """Jarvis march; deliberately different from producer monotone-chain hull."""
    points=sorted(set(points))
    if len(points)<2:return points
    start=points[0];result=[];current=start
    while True:
        result.append(current)
        candidate=next(p for p in points if p!=current)
        for p in points:
            if p==current:continue
            cross=_turn(current,candidate,p)
            if cross<0 or (cross==0 and _dot(_minus(p,current),_minus(p,current))>_dot(_minus(candidate,current),_minus(candidate,current))):candidate=p
        current=candidate
        if current==start:return result
        need(len(result)<=len(points),'convex hull traversal did not close')


def _area(poly):
    return abs(sum((a[0]*b[1]-a[1]*b[0] for a,b in zip(poly,poly[1:]+poly[:1])),Fraction(0)))/2 if len(poly)>2 else Fraction(0)


def _distance2(p,poly):
    if len(poly)==1:
        v=_minus(p,poly[0]);return _dot(v,v)
    if len(poly)>2 and all(_turn(a,b,p)>=0 for a,b in zip(poly,poly[1:]+poly[:1])):return Fraction(0)
    answers=[]
    for a,b in zip(poly,poly[1:]+poly[:1]):
        d=_minus(b,a);v=_minus(p,a);norm=_dot(d,d)
        if not norm:continue
        t=_dot(v,d)/norm
        if t<=0:q=a
        elif t>=1:q=b
        else:q=(a[0]+t*d[0],a[1]+t*d[1])
        v=_minus(p,q);answers.append(_dot(v,v))
    need(bool(answers),'inner hull lacks a usable edge')
    return min(answers)


def _intersect_add(corners,previous,u,h):
    """New vertices survive or lie at a new/old boundary intersection."""
    constraints=previous+[(u,h)]
    candidates=[p for p in corners if _dot(u,p)<=h]
    for v,g in previous:
        det=u[0]*v[1]-u[1]*v[0]
        if not det:continue
        p=((h*v[1]-u[1]*g)/det,(u[0]*g-h*v[0])/det)
        if all(_dot(a,p)<=b for a,b in constraints):candidates.append(p)
    return _hull(candidates)


def _triangles(design):
    origin=tuple(_f(x) for x in design.reference_origin);rows=[];norm_error=Fraction(0)
    for contact in design.contacts:
        cap=_f(contact.normal_cap) if contact.enabled and contact.normal_cap>0 else Fraction(0)
        n=tuple(_f(x) for x in contact.normal);mu=_f(contact.mu)
        tangent=(-n[1],n[0]);r=tuple(_f(x)-o for x,o in zip(contact.position,origin))
        minus=tuple(n[i]-mu*tangent[i] for i in range(2));plus=tuple(n[i]+mu*tangent[i] for i in range(2))
        edges=[(f[0],f[1],r[0]*f[1]-r[1]*f[0]) for f in (minus,plus)]
        vertices=[(Fraction(0),)*3]+[tuple(cap*x for x in f) for f in edges]
        rows.append((contact.id,cap,edges,vertices))
        norm_error=max(norm_error,abs(n[0]**2+n[1]**2-1))
    return rows,norm_error


def _allocation(rows,encoded,b,strict=True):
    need(isinstance(encoded,list) and len(encoded)==len(rows),'allocation contact count mismatch')
    pairs=[_pair(x) for x in encoded];w=[Fraction(0)]*3;violation=Fraction(0)
    for (_,cap,edges,_),(a,c) in zip(rows,pairs):
        violation=max(violation,-a,-c,a+c-cap)
        for j in range(3):w[j]+=a*edges[0][j]+c*edges[1][j]
    if strict:
        need(violation==0,'exact allocation violates a contact triangle')
        need(w[2]==b,'exact allocation does not balance prescribed moment')
    return (-w[0],-w[1]),w[2]-b,violation


def _points(encoded):
    need(isinstance(encoded,list) and len(encoded)<=260,'polygon vertex count invalid')
    return [_pair(p) for p in encoded]


def _snapshot(inner,outer,count):
    gap=max((_distance2(p,inner) for p in outer),default=Fraction(0))
    return {'queries':count,'area_inner_exact':str(_area(inner)),'area_outer_exact':str(_area(outer)),
            'hausdorff_squared_upper_exact':str(gap)}


def load_certificate(path):
    path=Path(path)
    need(path.stat().st_size<=30_000_000,'certificate exceeds 30 MB')
    def pairs(items):
        out={}
        for k,v in items:
            need(k not in out,'duplicate certificate JSON key');out[k]=v
        return out
    def constant(value):raise CertificateError('non-finite JSON constant '+value)
    return json.loads(path.read_text(encoding='utf-8'),object_pairs_hook=pairs,parse_constant=constant)


def verify_domain(design,report):
    try:return _verify(design,report)
    except (CertificateError,ValueError,TypeError,KeyError,IndexError,OverflowError,ZeroDivisionError) as exc:
        return {'passed':False,'method':'independent standard-library rational replay','error':str(exc),
                'design_sha256':design.digest}


def _verify(design,r):
    need(isinstance(r,dict),'certificate must be an object')
    unsigned={k:v for k,v in r.items() if k!='report_sha256'}
    digest=hashlib.sha256(json.dumps(unsigned,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
    need(r.get('report_sha256')==digest,'report checksum mismatch')
    need(r['certificate_schema']=='wrench-fixture-domain/1','unsupported certificate schema')
    need(r['model_contract']=='exact-rational-of-canonical-binary64-generators/1','unknown model contract')
    need(r['algorithm']=='adaptive-scalar-dual-exact/1','unknown adaptive algorithm contract')
    need(r['design_sha256']==design.digest,'design binding mismatch; a changed design needs a new analysis')
    need(type(r['budget']) is int and 1<=r['budget']<=128,'invalid query budget')
    need(not isinstance(r['external_moment_nm'],bool) and math.isfinite(r['external_moment_nm']),'invalid moment')
    need(not isinstance(r['tolerance_n'],bool) and math.isfinite(r['tolerance_n']) and r['tolerance_n']>=0,'invalid tolerance')
    b=-_f(r['external_moment_nm']);target2=_f(r['tolerance_n'])**2
    if 'display_case' in r:
        need(design.case(r['display_case']).wrench[2]==r['external_moment_nm'],'selected case does not match slice moment')
    need(rational(r['contact_moment_exact'])==b,'moment fields disagree')
    need(rational(r['tolerance_squared_exact'])==target2,'target fields disagree')
    rows,norm_error=_triangles(design)
    need(r['contact_ids']==[c[0] for c in rows],'contact identity/order mismatch')
    lo=sum((min(v[2] for v in c[3]) for c in rows),Fraction(0));hi=sum((max(v[2] for v in c[3]) for c in rows),Fraction(0))
    need(_pair(r['contact_moment_interval_exact'])==(lo,hi),'moment interval certificate mismatch')
    need(rational(r['normal_norm_squared_deviation_exact'])==norm_error,'normal rounding disclosure mismatch')
    xmin=sum((min(-v[0] for v in c[3]) for c in rows),Fraction(0));xmax=sum((max(-v[0] for v in c[3]) for c in rows),Fraction(0))
    ymin=sum((min(-v[1] for v in c[3]) for c in rows),Fraction(0));ymax=sum((max(-v[1] for v in c[3]) for c in rows),Fraction(0))
    outer=_hull([(xmin,ymin),(xmax,ymin),(xmax,ymax),(xmin,ymax)])
    need(_points(r['base_box_exact'])==outer,'base enclosure mismatch')
    samples=r['samples'];need(isinstance(samples,list) and len(samples)<=r['budget'],'too many support queries')
    need(type(r['query_count']) is int and r['query_count']==len(samples),'query count mismatch')
    need(type(r['lp_calls']) is int and r['lp_calls']==len(samples),'LP call count mismatch')
    need(r['enclosure_valid'] is True,'certificate does not claim a valid enclosure')
    if not lo<=b<=hi:
        need(r['status']=='empty' and r['target_met'] is False and not samples and r['dimension_inner']==-1,'empty-slice status mismatch')
        for key in ['inner_vertices_exact','outer_vertices_exact','inner_vertices_n','outer_vertices_n','trace']:need(r[key]==[],'empty slice contains polygon/history')
        need(r['seed_coefficients_exact'] is None and r['seed_point_exact'] is None,'empty slice has seed')
        need(r['hausdorff_squared_upper_exact'] is None and r['hausdorff_upper_n'] is None,'empty slice has a distance assertion')
        need(all(rational(r[k])==0 for k in ['area_inner_exact','area_outer_exact','area_gap_exact']),'empty slice has nonzero area')
        need(r['exact_candidates_checked']==0 and r['lp_nonoptimal_calls']==0,'empty slice has solver work')
        return {'passed':True,'status':'empty','design_sha256':design.digest,'report_sha256':digest,
                'method':'independent exact moment-interval exclusion','lp_calls_in_replay':0,
                'claim_scope':'Saved rational generator model only.'}
    seed,_,_=_allocation(rows,r['seed_coefficients_exact'],b)
    need(_pair(r['seed_point_exact'])==seed,'seed point mismatch')
    points=[seed];inner=_hull(points);planes=[((Fraction(1),Fraction(0)),xmax),((Fraction(-1),Fraction(0)),-xmin),
        ((Fraction(0),Fraction(1)),ymax),((Fraction(0),Fraction(-1)),-ymin)]
    trace=[_snapshot(inner,outer,0)];seen=set();candidate_count=0;nonoptimal=0
    for index,s in enumerate(samples,1):
        u=_pair(s['direction_exact']);need(max(map(abs,u))==1,'query direction must use infinity-norm normalization')
        need(u not in seen,'repeated support direction');seen.add(u)
        need(s['direction_n']==[float(x) for x in u],'display direction mismatch')
        point,_,_=_allocation(rows,s['coefficients_exact'],b)
        need(_pair(s['point_exact'])==point and s['point_n']==[float(x) for x in point],'support point mismatch')
        q=rational(s['multiplier_exact']);upper=q*b;ml=Fraction(0);mh=Fraction(0);breakpoints={Fraction(0)}
        for _,_,_,vertices in rows:
            a=[-_dot(u,v[:2]) for v in vertices]
            vals=[av-q*v[2] for av,v in zip(a,vertices)];high=max(vals);upper+=high
            moments=[v[2] for v,z in zip(vertices,vals) if z==high];ml+=min(moments);mh+=max(moments)
            for j,k in combinations(range(3),2):
                difference=vertices[j][2]-vertices[k][2]
                if difference:breakpoints.add((a[j]-a[k])/difference)
        need(rational(s['support_exact'])==upper,'support upper bound arithmetic mismatch')
        need(_dot(u,point)==upper,'primal support and independent upper bound differ')
        need(_pair(s['dual_face_moment_interval_exact'])==(ml,mh) and ml<=b<=mh,'dual face interval mismatch')
        need(q in breakpoints,'multiplier is not a recorded-model breakpoint')
        need(type(s['breakpoint_count']) is int and s['breakpoint_count']==len(breakpoints),'breakpoint count mismatch')
        need(type(s['exact_candidates_checked']) is int and 1<=s['exact_candidates_checked']<=len(breakpoints),'invalid exact search cost')
        candidate_count+=s['exact_candidates_checked'];lp=s['lp']
        need(type(lp['status']) is int and 0<=lp['status']<=4,'invalid LP diagnostic status')
        need(type(lp['iterations']) is int and lp['iterations']>=0,'invalid LP iterations')
        rational(lp['multiplier_guess_exact'])
        nonoptimal+=lp['status']!=0
        if lp['raw_coefficients_exact'] is not None:
            raw_point,residual,violation=_allocation(rows,lp['raw_coefficients_exact'],b,strict=False)
            raw_support=_dot(u,raw_point)
            need(rational(lp['moment_residual_exact'])==residual,'LP residual evidence mismatch')
            need(rational(lp['triangle_violation_exact'])==violation,'LP triangle residual mismatch')
            need(rational(lp['support_exact'])==raw_support,'LP objective evidence mismatch')
            need(rational(lp['candidate_support_difference_exact'])==upper-raw_support,'LP optimality gap evidence mismatch')
        points.append(point);inner=_hull(points)
        outer=_intersect_add(outer,planes,u,upper);planes.append((u,upper))
        need(bool(outer),'verified nonempty slice lost its independent outer polygon')
        trace.append(_snapshot(inner,outer,index))
    need(r['trace']==trace,'refinement history differs from independent replay')
    need(r['exact_candidates_checked']==candidate_count and r['lp_nonoptimal_calls']==nonoptimal,'aggregate solver cost mismatch')
    need(_points(r['inner_vertices_exact'])==inner,'inner hull mismatch')
    need(_points(r['outer_vertices_exact'])==outer,'outer intersection mismatch')
    need(r['inner_vertices_n']==[[float(x) for x in p] for p in inner],'display inner polygon mismatch')
    need(r['outer_vertices_n']==[[float(x) for x in p] for p in outer],'display outer polygon mismatch')
    need(type(r['dimension_inner']) is int and r['dimension_inner']==min(2,len(inner)-1),'inner dimension mismatch')
    ai,ao=_area(inner),_area(outer);gap=rational(trace[-1]['hausdorff_squared_upper_exact'])
    need(rational(r['area_inner_exact'])==ai and rational(r['area_outer_exact'])==ao and rational(r['area_gap_exact'])==ao-ai,'area enclosure mismatch')
    need(rational(r['hausdorff_squared_upper_exact'])==gap,'distance enclosure mismatch')
    display=r['hausdorff_upper_n'];need(not isinstance(display,bool) and math.isfinite(display) and display>=0,'invalid displayed distance')
    need(_f(display)**2>=gap,'displayed distance rounds inward')
    if display:need(_f(math.nextafter(display,-math.inf))**2<gap,'displayed distance is not the tight upward float')
    met=gap<=target2
    need(r['target_met'] is met,'target success flag differs from exact gap comparison')
    if met:need(r['status']=='target_met','target met but status disagrees')
    else:
        need(r['status'] in {'budget_exhausted','stalled'},'unmet target reported as success')
        if r['status']=='budget_exhausted':need(len(samples)==r['budget'],'budget was not exhausted')
    return {'passed':True,'status':r['status'],'design_sha256':design.digest,'report_sha256':digest,
        'method':'independent rational primal/upper-bound equality, boundary intersections, gift-wrap hull and full-history distance replay',
        'lp_calls_in_replay':0,'support_certificates_checked':len(samples),'history_states_checked':len(trace),
        'area_inner_exact':str(ai),'area_outer_exact':str(ao),'hausdorff_squared_upper_exact':str(gap),
        'target_met':met,'claim_scope':'Exact enclosure for saved rational generator model; measurement and normalization error excluded.'}


def main(argv=None):
    """Standalone audit entry point usable without NumPy/SciPy/Matplotlib imports."""
    import argparse
    import sys
    from .model import Design,DesignError,write_json
    parser=argparse.ArgumentParser(description='Replay an exact force-slice certificate without an LP solver')
    parser.add_argument('design');parser.add_argument('certificate');parser.add_argument('--out')
    args=parser.parse_args(argv)
    try:
        result=verify_domain(Design.load(args.design),load_certificate(args.certificate))
        if args.out:write_json(args.out,result)
        print(json.dumps(result,ensure_ascii=False,indent=2))
        return 0 if result['passed'] else 4
    except (DesignError,CertificateError,OSError,json.JSONDecodeError) as exc:
        print('wrench-fixture replay: '+str(exc),file=sys.stderr);return 2


if __name__=='__main__':raise SystemExit(main())

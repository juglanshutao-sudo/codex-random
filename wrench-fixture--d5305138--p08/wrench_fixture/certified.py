"""Adaptive force slices with exact rational certificates for the saved generator model.

HiGHS proposes a multiplier. A finite scalar-dual face reconstruction supplies the
actual proof. The independent replayer does not import this module.
"""
from fractions import Fraction as Q
import hashlib
from itertools import combinations
import json
import math
import numpy as np
from scipy.optimize import linprog
from .model import DesignError, number
from . import __version__

MODEL = 'exact-rational-of-canonical-binary64-generators/1'
SCHEMA = 'wrench-fixture-domain/1'
OPTIONS = {'primal_feasibility_tolerance':1e-9,'dual_feasibility_tolerance':1e-9,'time_limit':30.0}
ZERO = Q(0)


def _q(x):
    return Q.from_float(float(x))


def seal(report):
    report.pop('report_sha256',None)
    payload=json.dumps(report,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
    report['report_sha256']=hashlib.sha256(payload.encode()).hexdigest()
    return report


def _dot(a,b):return sum((x*y for x,y in zip(a,b)),ZERO)
def _sub(a,b):return tuple(x-y for x,y in zip(a,b))
def _cross(a,b):return a[0]*b[1]-a[1]*b[0]
def _strings(items):return [str(x) for x in items]
def _points(items):return [_strings(x) for x in items]


def _hull(points):
    points=sorted(set(points))
    if len(points)<=1:return points
    low=[]
    for p in points:
        while len(low)>1 and _cross(_sub(low[-1],low[-2]),_sub(p,low[-1]))<=0:low.pop()
        low.append(p)
    high=[]
    for p in reversed(points):
        while len(high)>1 and _cross(_sub(high[-1],high[-2]),_sub(p,high[-1]))<=0:high.pop()
        high.append(p)
    return low[:-1]+high[:-1]


def _area(poly):
    if len(poly)<3:return ZERO
    return abs(sum((_cross(poly[i],poly[(i+1)%len(poly)]) for i in range(len(poly))),ZERO))/2


def _clip(poly,u,h):
    if not poly:return []
    if len(poly)==1:return poly if _dot(u,poly[0])<=h else []
    result=[]
    for start,end in zip(poly,poly[1:]+poly[:1]):
        a,b=_dot(u,start)-h,_dot(u,end)-h
        if a<=0:result.append(start)
        if (a<0 and b>0) or (a>0 and b<0):
            t=a/(a-b)
            result.append(tuple(x+t*(y-x) for x,y in zip(start,end)))
        elif a>0 and b==0:result.append(end)
    return _hull(result)


def _distance_squared(point,poly):
    if not poly:raise ArithmeticError('empty inner polygon')
    if len(poly)==1:
        d=_sub(point,poly[0]);return _dot(d,d),poly[0]
    if len(poly)>=3 and all(_cross(_sub(b,a),_sub(point,a))>=0 for a,b in zip(poly,poly[1:]+poly[:1])):
        return ZERO,point
    best=None
    edges=list(zip(poly,poly[1:]+poly[:1])) if len(poly)>2 else [(poly[0],poly[1])]
    for a,b in edges:
        delta=_sub(b,a);t=max(ZERO,min(Q(1),_dot(_sub(point,a),delta)/_dot(delta,delta)))
        near=tuple(x+t*d for x,d in zip(a,delta));distance=_sub(point,near)
        item=(_dot(distance,distance),near)
        if best is None or item<best:best=item
    return best


def _sqrt_upper(value):
    """Smallest finite binary64 at least sqrt(value), without a float(value).

    Choose the root's binary64 grid, then ceil its significand using integer
    arithmetic. This handles subnormal roots and squared values outside the
    float range without walking ULPs. See v3/docs/ops-v3-001.md for the proof.
    """
    try:value=Q(value)
    except (ValueError,OverflowError) as exc:
        raise ValueError('squared distance must be finite') from exc
    if value<0:raise ValueError('squared distance must be nonnegative')
    if not value:return 0.0
    numerator,denominator=value.numerator,value.denominator
    exponent=numerator.bit_length()-denominator.bit_length()
    # Correct the bit-length estimate to floor(log2(value)), exactly.
    if exponent>=0:
        if numerator<denominator<<exponent:exponent-=1
    elif numerator<<(-exponent)<denominator:exponent-=1
    root_exponent=exponent//2
    if root_exponent>1023:raise OverflowError('distance has no finite binary64 upper bound')
    quantum=max(root_exponent-52,-1074)
    if quantum>=0:denominator<<=2*quantum
    else:numerator<<=-2*quantum
    significand=math.isqrt(numerator//denominator)
    if significand*significand*denominator<numerator:significand+=1
    # significand <= 2**53, hence float(significand) is exact. ldexp is
    # exact on this representable grid; a carry above max-finite must fail.
    try:return math.ldexp(float(significand),quantum)
    except OverflowError as exc:
        raise OverflowError('distance has no finite binary64 upper bound') from exc


def _model(design):
    contacts=[]
    origin=tuple(map(_q,design.reference_origin))
    error=ZERO
    for c in design.contacts:
        nx,ny=map(_q,c.normal);mu=_q(c.mu);cap=_q(c.normal_cap) if c.available else ZERO
        rx,ry=_sub(tuple(map(_q,c.position)),origin)
        edges=[]
        for sign in (-1,1):
            fx,fy=nx-sign*mu*ny,ny+sign*mu*nx
            edges.append((fx,fy,rx*fy-ry*fx))
        vertices=[(ZERO,ZERO,ZERO)]+[tuple(cap*x for x in e) for e in edges]
        contacts.append({'id':c.id,'cap':cap,'edges':edges,'vertices':vertices})
        error=max(error,abs(nx*nx+ny*ny-1))
    return contacts,error


def _coefficients(states,contacts):
    return [(c['cap'] if j==1 else ZERO,c['cap'] if j==2 else ZERO) for j,c in zip(states,contacts)]


def _wrench(contacts,coefficients):
    result=[ZERO,ZERO,ZERO]
    for c,pair in zip(contacts,coefficients):
        for edge,coefficient in zip(c['edges'],pair):
            for j in range(3):result[j]+=edge[j]*coefficient
    return tuple(result)


def _mix(left,right,t):return [tuple(a+t*(b-a) for a,b in zip(x,y)) for x,y in zip(left,right)]


def _seed(contacts,b):
    lows=[min(range(3),key=lambda j:c['vertices'][j][2]) for c in contacts]
    highs=[max(range(3),key=lambda j:c['vertices'][j][2]) for c in contacts]
    lo,hi=_coefficients(lows,contacts),_coefficients(highs,contacts)
    ml,mh=_wrench(contacts,lo)[2],_wrench(contacts,hi)[2]
    coefficients=lo if ml==mh else _mix(lo,hi,(b-ml)/(mh-ml))
    return coefficients


def _box(contacts):
    lo=[sum((min(-v[j] for v in c['vertices']) for c in contacts),ZERO) for j in (0,1)]
    hi=[sum((max(-v[j] for v in c['vertices']) for c in contacts),ZERO) for j in (0,1)]
    return _hull([(lo[0],lo[1]),(hi[0],lo[1]),(hi[0],hi[1]),(lo[0],hi[1])])


def _numeric_query(contacts,u,b):
    active=[(i,c) for i,c in enumerate(contacts) if c['cap']>0]
    scale=max(Q(1),*(abs(v[j]) for _,c in active for v in c['vertices'] for j in (0,1)))
    moment_scale=max([abs(v[2]) for _,c in active for v in c['vertices']]+[ZERO])
    objective=[float(_dot(u,v[:2])/scale) for _,c in active for v in c['vertices'][1:]]
    B=np.zeros((len(active),2*len(active)))
    for i in range(len(active)):B[i,2*i:2*i+2]=1
    eq=[[float(v[2]/moment_scale) for _,c in active for v in c['vertices'][1:]]] if moment_scale else None
    rhs=[float(b/moment_scale)] if moment_scale else None
    try:
        result=linprog(objective,A_ub=B,b_ub=np.ones(len(active)),A_eq=eq,b_eq=rhs,bounds=(0,None),method='highs',options=OPTIONS)
        status=int(result.status)
        record={'status':status,'message':str(result.message),'iterations':int(result.nit or 0)}
        guess=ZERO
        if status==0 and all(math.isfinite(float(x)) for x in result.x):
            raw=[(ZERO,ZERO) for _ in contacts]
            for k,(i,c) in enumerate(active):raw[i]=tuple(_q(x)*c['cap'] for x in result.x[2*k:2*k+2])
            w=_wrench(contacts,raw)
            violation=max([ZERO]+[max(-x,-y,x+y-c['cap']) for c,(x,y) in zip(contacts,raw)])
            record.update({'raw_coefficients_exact':[_strings(p) for p in raw],'moment_residual_exact':str(w[2]-b),
                           'triangle_violation_exact':str(violation),'support_exact':str(-_dot(u,w[:2]))})
            if moment_scale:
                marginal=float(result.eqlin.marginals[0])
                if math.isfinite(marginal):guess=-_q(marginal)*scale/moment_scale
        else:record['raw_coefficients_exact']=None
        record['multiplier_guess_exact']=str(guess)
        return guess,record
    except (ValueError,FloatingPointError,OverflowError,RuntimeError) as exc:
        return ZERO,{'status':4,'message':str(exc),'iterations':0,'raw_coefficients_exact':None,'multiplier_guess_exact':'0'}


def _support(contacts,u,b):
    guess,lp=_numeric_query(contacts,u,b)
    objectives=[[-_dot(u,v[:2]) for v in c['vertices']] for c in contacts]
    breakpoints={ZERO}
    for c,a in zip(contacts,objectives):
        for j,k in combinations(range(3),2):
            delta=c['vertices'][j][2]-c['vertices'][k][2]
            if delta:breakpoints.add((a[j]-a[k])/delta)
    candidates=sorted(breakpoints,key=lambda q:(abs(q-guess),q))
    for visited,q in enumerate(candidates,1):
        low_states=[];high_states=[];total=ZERO
        for c,a in zip(contacts,objectives):
            values=[value-q*v[2] for value,v in zip(a,c['vertices'])]
            best=max(values);ties=[i for i,value in enumerate(values) if value==best]
            low_states.append(min(ties,key=lambda j:c['vertices'][j][2]))
            high_states.append(max(ties,key=lambda j:c['vertices'][j][2]))
            total+=best
        low,high=_coefficients(low_states,contacts),_coefficients(high_states,contacts)
        ml,mh=_wrench(contacts,low)[2],_wrench(contacts,high)[2]
        if ml<=b<=mh:
            coefficients=low if ml==mh else _mix(low,high,(b-ml)/(mh-ml))
            w=_wrench(contacts,coefficients);point=(-w[0],-w[1]);upper=q*b+total
            if w[2]!=b or _dot(u,point)!=upper:raise ArithmeticError('exact support reconstruction failed')
            if 'support_exact' in lp:lp['candidate_support_difference_exact']=str(upper-Q(lp['support_exact']))
            return {'direction_exact':_strings(u),'direction_n':[float(x) for x in u],
                    'point_exact':_strings(point),'point_n':[float(x) for x in point],
                    'support_exact':str(upper),'multiplier_exact':str(q),
                    'coefficients_exact':[_strings(p) for p in coefficients],
                    'dual_face_moment_interval_exact':[str(ml),str(mh)],
                    'exact_candidates_checked':visited,'breakpoint_count':len(candidates),'lp':lp}
    raise ArithmeticError('finite scalar dual search did not expose the requested moment')


def _snapshot(inner,outer,count):
    distances=[(_distance_squared(v,inner)[0],v,_distance_squared(v,inner)[1]) for v in outer]
    gap=max((x[0] for x in distances),default=ZERO)
    return {'queries':count,'area_inner_exact':str(_area(inner)),'area_outer_exact':str(_area(outer)),
            'hausdorff_squared_upper_exact':str(gap)},sorted(distances,reverse=True)


def adaptive_domain(design,moment=0.0,*,tolerance=0.05,budget=48):
    moment=number(moment,'external moment in N*m');tolerance=number(tolerance,'distance tolerance in N')
    if tolerance<0:raise DesignError('distance tolerance must be nonnegative')
    if type(budget) is not int or not 1<=budget<=128:raise DesignError('query budget must be an integer from 1 to 128')
    contacts,norm_error=_model(design);b=-_q(moment)
    lo=sum((min(v[2] for v in c['vertices']) for c in contacts),ZERO)
    hi=sum((max(v[2] for v in c['vertices']) for c in contacts),ZERO)
    report={'certificate_schema':SCHEMA,'algorithm':'adaptive-scalar-dual-exact/1','software_version':__version__,'model_contract':MODEL,'design_sha256':design.digest,
            'external_moment_nm':moment,'contact_moment_exact':str(b),
            'tolerance_n':tolerance,'tolerance_squared_exact':str(_q(tolerance)**2),'budget':budget,
            'contact_ids':[c['id'] for c in contacts],'contact_moment_interval_exact':[str(lo),str(hi)],
            'normal_norm_squared_deviation_exact':str(norm_error),'samples':[],
            'claim_scope':'Exact enclosure for the saved rational generator model, not measurement, ideal-normal or hardware error.',
            'base_box_exact':_points(_box(contacts)),'trace':[]}
    if not lo<=b<=hi:
        report.update({'status':'empty','target_met':False,'enclosure_valid':True,'dimension_inner':-1,
            'seed_coefficients_exact':None,'seed_point_exact':None,'inner_vertices_exact':[],'outer_vertices_exact':[],
            'inner_vertices_n':[],'outer_vertices_n':[],'area_inner_exact':'0','area_outer_exact':'0','area_gap_exact':'0',
            'hausdorff_squared_upper_exact':None,'hausdorff_upper_n':None,'query_count':0,'lp_calls':0,
            'exact_candidates_checked':0,'lp_nonoptimal_calls':0,'reason':'requested contact moment lies outside the exact attainable interval'})
        return seal(report)
    seed=_seed(contacts,b);sw=_wrench(contacts,seed);seed_point=(-sw[0],-sw[1])
    report['seed_coefficients_exact']=[_strings(p) for p in seed];report['seed_point_exact']=_strings(seed_point)
    points=[seed_point];inner=_hull(points);outer=_box(contacts);directions=set()
    snapshot,distances=_snapshot(inner,outer,0);report['trace'].append(snapshot)
    cardinal=[(Q(1),ZERO),(ZERO,Q(1)),(Q(-1),ZERO),(ZERO,Q(-1))]
    status=None
    while len(report['samples'])<budget:
        if Q(snapshot['hausdorff_squared_upper_exact'])<=_q(tolerance)**2:
            status='target_met';break
        if cardinal:
            direction=cardinal.pop(0)
        else:
            direction=None
            for gap,v,near in distances:
                if not gap:continue
                delta=_sub(v,near);scale=max(map(abs,delta));candidate=tuple(x/scale for x in delta)
                if candidate not in directions:
                    direction=candidate;break
            if direction is None:status='stalled';break
        directions.add(direction)
        sample=_support(contacts,direction,b);report['samples'].append(sample)
        point=tuple(Q(x) for x in sample['point_exact']);points.append(point);inner=_hull(points)
        outer=_clip(outer,direction,Q(sample['support_exact']))
        if not outer:raise ArithmeticError('certified nonempty slice lost its outer enclosure')
        snapshot,distances=_snapshot(inner,outer,len(report['samples']));report['trace'].append(snapshot)
    target=Q(snapshot['hausdorff_squared_upper_exact'])<=_q(tolerance)**2
    if target:status='target_met'
    elif status is None:status='budget_exhausted'
    report.update({'status':status,'target_met':target,'enclosure_valid':True,'dimension_inner':min(2,len(inner)-1),
        'inner_vertices_exact':_points(inner),'outer_vertices_exact':_points(outer),
        'inner_vertices_n':[[float(x) for x in p] for p in inner],'outer_vertices_n':[[float(x) for x in p] for p in outer],
        'area_inner_exact':snapshot['area_inner_exact'],'area_outer_exact':snapshot['area_outer_exact'],
        'area_gap_exact':str(_area(outer)-_area(inner)),
        'hausdorff_squared_upper_exact':snapshot['hausdorff_squared_upper_exact'],
        'hausdorff_upper_n':_sqrt_upper(Q(snapshot['hausdorff_squared_upper_exact'])),
        'query_count':len(report['samples']),'lp_calls':len(report['samples']),
        'exact_candidates_checked':sum(s['exact_candidates_checked'] for s in report['samples']),
        'lp_nonoptimal_calls':sum(s['lp']['status']!=0 for s in report['samples']),
        'reason':'distance target proven by exact enclosure' if target else 'valid enclosure retained; requested distance target not established'})
    return seal(report)

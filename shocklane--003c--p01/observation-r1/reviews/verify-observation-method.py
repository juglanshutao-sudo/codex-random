#!/usr/bin/env python3
"""Independent audit of FDEEP-003CD6C1-P01-R1, Python 3.10+ standard library.

Usage: python -B verify-observation-method.py PATH_TO_SHOCKLANE_PROJECT
The candidate contributes the frozen protocol, archived CSVs, and the optional
checks of its two solver modules. Independent trajectories are formed before
either of those modules is loaded. Writes no files.
"""
import collections
import csv
import importlib
import itertools
import json
import math
import random
import sys
from collections import Counter, defaultdict
from fractions import Fraction, Fraction as F
from pathlib import Path

if len(sys.argv) != 2:
    raise SystemExit(__doc__)
root = Path(sys.argv[1]).resolve()


def exact_profile(n, left, right, t, *, offset=F(0)):
    dx=F(2,n)
    x0=dx*offset  # offset in cells
    xjump=x0+(1-left-right)*t
    vals=[]
    for i in range(n):
        xl=-1+i*dx
        xr=xl+dx
        left_length=max(0,min(xr,xjump)-xl)
        vals.append(float((left_length*left+(dx-left_length)*right)/dx))
    return vals

def f(x):
    return x-x*x

def godunov_flux(a,b):
    # Shock speed picks the trace. For rarefaction, pick the characteristic
    # value on the side of x/t=0 or the sonic value if it lies inside the fan.
    if a<=b:
        z=a if a+b<=1 else b
    else:
        z=min(a,max(.5,b))
    return f(z)

def advance(u,left,right,lam,scheme):
    v=[left,*u,right]
    if scheme=='classical_lf':
        states=[(a+c)/2-lam*(f(c)-f(a))/2 for a,c in zip(v,v[2:])]
        def flux(a,b):
            return (f(a)+f(b))/2-(b-a)/(2*lam)
    elif scheme=='fixed_rusanov':
        states=[b+lam*(a-2*b+c+f(a)-f(c))/2 for a,b,c in zip(v,v[1:],v[2:])]
        def flux(a,b):
            return (f(a)+f(b)+a-b)/2
    elif scheme=='godunov':
        flux=godunov_flux
        states=[b+lam*(flux(a,b)-flux(b,c)) for a,b,c in zip(v,v[1:],v[2:])]
    else:
        raise AssertionError(scheme)
    return states,flux(v[0],v[1]),flux(v[-2],v[-1])

def validate_original(folder):
    sys.path.insert(0,str(folder))
    sol=importlib.import_module("solver")
    rng=random.Random(1)
    maximum=[0,0,0]
    mass=0
    for k in range(100):
        n=rng.randrange(8,65)
        l,r,lam=rng.random(),rng.random(),rng.random()
        density=[rng.random() for _ in range(n)]
        for j,scheme in enumerate(['godunov','fixed_rusanov','classical_lf']):
            ref,gi,go=advance(density,l,r,lam,scheme)
            out,fi,fo=sol.step(density,l,r,lam,scheme)
            maximum[j]=max(maximum[j],abs(fi-gi),abs(fo-go),max(abs(x-y) for x,y in zip(ref,out)))
            mass=max(mass,abs(sum(y-x for x,y in zip(density,out))-lam*(fi-fo)))
    truthmax=0
    for l,r in [(F(3,20),F(13,20)),(F(7,20),F(17,20)),(F(1,4),F(3,4)),(F(3,8),F(3,8))]:
        for n in [17,100,200,400]:
            for k in range(23):
                t=F(k,100)
                off=F(7,20)
                ref=exact_profile(n,l,r,t,offset=off)
                got=sol.exact_shock(n,float(l),float(r),float(t),origin=float(off*F(2,n)))
                truthmax=max(truthmax,max(abs(x-y) for x,y in zip(ref,got)))
    print('300 updates max errors [Godunov, Rusanov, LF]',maximum,'max balance per normalized step',mass)
    print('368 projected profiles max cell difference',truthmax)


protocol=json.loads((root/"observation-r1/protocol.json").read_text())
end=protocol["end_tick"]
events=protocol["events"]
scale=protocol["ticks_per_unit"]
coordinates=list(map(F,protocol["sensors"]))
offsets=list(map(F,protocol["threshold_offsets"] ))
tol=protocol["tie_tolerance"]
schemes=['godunov','classical_lf','fixed_rusanov']
modes='base_hold base_linear split matched_hold matched_linear'.split()
lookup={}
terminals={}
groups={}
alarms={}
sensorrows={}
maxclosure=0
maxbounds=0
for n in protocol['grids']:
    h=F(2,n)
    k_count=n//4
    ubasic=[i*(end//k_count) for i in range(k_count+1)]
    matched=k_count+len(events)
    umat=[i*(end//matched) for i in range(matched+1)]
    cut=sorted(set(ubasic+events))
    assert cut!=umat and len(cut)==len(umat) and set(events).isdisjoint(umat+ubasic)
    cells=[int((x+1)//h) for x in coordinates]
    for case,scene in protocol['cases'].items():
        l,r,x0=(F(scene[k]) for k in ['left','right','origin'])
        exact={t:exact_profile(n,l,r,F(t,scale),offset=x0/h) for t in set(events)|{0,end}}
        def m(a):
            return float(h)*math.fsum(a)
        def error(a,t):
            return m([abs(a0-a1) for a0,a1 in zip(a,exact[t])])
        for scheme in schemes:
            for clock,nodes,readers in [('base',ubasic,['base_hold','base_linear']),('event',cut,['split']),('matched',umat,['matched_hold','matched_linear'])]:
                u={0:exact[0]}
                gain={0:0}
                cumulative=[]
                startmass=m(u[0]); step_err=0; node_err=0; lo=min(u[0]); hi=max(u[0])
                for t,t2 in zip(nodes,nodes[1:]):
                    delta=F(t2-t,scale)
                    v,fin,fout=advance(u[t],float(l),float(r),float(delta/h),scheme)
                    u[t2]=v
                    cumulative.append(float(delta)*(fin-fout))
                    gain[t2]=math.fsum(cumulative)
                    step_err=max(step_err,abs(m(v)-m(u[t])-cumulative[-1])); node_err=max(node_err,abs(m(v)-startmass-gain[t2])); lo=min(lo,min(v)); hi=max(hi,max(v))
                    maxclosure=max(maxclosure,abs(m(v)-startmass-gain[t2]))
                    maxbounds=max(maxbounds,float(l)-min(v),max(v)-float(r))
                for read in readers:
                    idx=(case,n,scheme,read)
                    terminals[idx]={'steps':len(nodes)-1,'el1':error(u[end],end),'mgain':gain[end],'resid':m(u[end])-startmass-gain[end], 'step_err':step_err, 'node_err':node_err, 'lo':lo,'hi':hi}
                    es=[]
                    confs={o:collections.Counter() for o in offsets}
                    for t in events:
                        a=max(x for x in nodes if x<=t);b=min(x for x in nodes if x>=t)
                        hold=read.endswith('hold')
                        if a==b or hold:
                            arr=u[a]
                            g=gain[a]
                            avail=t
                            ref=a
                            steps=nodes.index(a)
                        else:
                            theta=(t-a)/(b-a)
                            arr=[x+theta*(y-x) for x,y in zip(u[a],u[b])]
                            g=gain[a]+theta*(gain[b]-gain[a])
                            ref=t
                            steps=nodes.index(b)
                            avail=b
                        el=error(arr,t)
                        es.append(el)
                        lookup[(*idx,t)]={'a':a,'b':b,'ref':ref,'avail':avail,'age':t-ref,'wait':avail-t,'steps':steps,'el1':el, 'resid':m(arr)-startmass-g,'target_mass_difference':m(arr)-m(exact[t])}
                        for j,cell in enumerate(cells):
                            sensorrows[(*idx,t,j)]={'e':exact[t][cell],'v':arr[cell],'cell':cell}
                            for o in offsets:
                                threshold=float((l+r)/2+o)
                                truth=exact[t][cell]>=threshold-tol
                                pred=arr[cell]>=threshold-tol
                                label={(True,True):'tp',(True,False):'fn',(False,True):'fp',(False,False):'tn'}[truth,pred]
                                confs[o][label]+=1
                    groups[idx]={'emean':math.fsum(es)/len(es),'emax':max(es)}
                    for o in offsets:
                        alarms[(*idx,o)]={t:confs[o][t] for t in ('tp','fp','fn','tn')}
def main():
    print(f'{len(lookup)} policy-events, {len(sensorrows)} sensor readings, {len(alarms)} confusion matrices, {len(terminals)} end states')
    print(f'max accepted-state mass residual {maxclosure:g}, max bounds overshoot {maxbounds:g}')
    print('max snapshot mass residual',max(abs(d['resid']) for d in lookup.values()))
    for n in protocol['grids']:
        for read in modes:
            waits=[lookup[('east',n,'godunov',read,t)]['wait'] for t in events]
            ages=[lookup[('east',n,'godunov',read,t)]['age'] for t in events]
            print('latency ticks',n,read,'max wait, deadline passes, max age',max(waits),sum(x<=protocol['deadline_ticks'] for x in waits),max(ages))
    inversions=[]
    for case,n,scheme in itertools.product(protocol['cases'],protocol['grids'],schemes):
        for group in [['base_hold','base_linear'],['split','matched_hold','matched_linear']]:
            for a,b in itertools.combinations(group,2):
                lhs,rhs=(case,n,scheme,a),(case,n,scheme,b)
                if groups[lhs]['emean']>groups[rhs]['emean']:
                    lhs,rhs=rhs,lhs
                def misses(k):
                    d=alarms[(*k,F(0))]
                    return d['fp']+d['fn']
                if groups[lhs]['emean']+1e-12<groups[rhs]['emean'] and misses(lhs)>misses(rhs):
                    inversions.append((lhs,rhs[-1],groups[lhs]['emean'],groups[rhs]['emean'],misses(lhs),misses(rhs)))
    print('inversions',len(inversions))
    for item in inversions:
        print(item)


main()
path = root / "observation-r1" / "raw"

def compare(name,expected,cast,fields,ints=()):
    checked=set()
    differences=defaultdict(float)
    n=0
    for row in csv.DictReader((path/name).open()):
        key=cast(row)
        assert key not in checked, (name,key)
        checked.add(key)
        d=expected[key]
        for out,ref in fields.items():
            delta=abs(float(row[out])-d[ref])
            differences[out]=max(differences[out],delta)
            assert delta <= (0 if out in ints else 1e-12), (name,key,out,d[ref],row[out],delta)
        n+=1
    missing=set(expected)-checked
    assert not missing,(name, list(missing)[:3],len(missing))
    print(f'{name} {n} complete unique records; maxima by field: {dict(differences)}')
def base(r):
    return r['case'],int(r['n']),r['scheme'],r['policy']
def event(r):
    return *base(r),int(r['target_tick'])
def sensor(r):
    return *event(r),coordinates.index(Fraction(r['sensor_x']))
compare('events.csv',lookup,event,
        dict(left_tick='a',right_tick='b',represented_tick='ref',publish_tick='avail',age_ticks='age',latency_ticks='wait',updates_needed='steps',l1='el1',represented_mass_residual='resid',target_mass_error='target_mass_difference'),
        'left_tick right_tick represented_tick publish_tick age_ticks latency_ticks updates_needed'.split())
compare('sensors.csv',sensorrows,sensor,
        dict(exact='e',observed='v',cell_index='cell'),['cell_index'])
compare('runs.csv',terminals,base,
        dict(steps='steps',endpoint_l1='el1',boundary_net_inflow='mgain',mass_residual='resid',max_step_mass_residual='step_err',max_node_mass_residual='node_err',min_density='lo',max_density='hi'),['steps'])


dest = root / "observation-r1" / "summary"
def get(name):
    with (dest/(name+'.csv')).open() as f: return list(csv.DictReader(f))
def assert_eq_or_close(col,actual,expected):
    if isinstance(expected,(float,int,F)): assert abs(float(actual)-float(expected)) < 1e-12, (col,actual,expected)
    else: assert actual==expected,(col,actual,expected)
def summarize(k,o):
    case,n,scheme,policy=k
    es=[lookup[(*k,t)] for t in events]
    def stats(conds):
        mat=Counter()
        for t,event in zip(events,es):
            if not conds(event): continue
            for si in range(len(coordinates)):
                rr=sensorrows[(*k,t,si)]
                truth=rr['e']>=threshold-tol
                pred=rr['v']>=threshold-tol
                mat[(truth,pred)]+=1
        return {'tp':mat[(True,True)],'fn':mat[(True,False)],'fp':mat[(False,True)],'tn':mat[(False,False)]}
    vals=protocol['cases'][case]
    threshold=(F(vals['left'])+F(vals['right']))/2+o
    out=dict(case=case,n=n,scheme=scheme,policy=policy,steps=terminals[k]['steps'],threshold_offset=str(o),threshold=threshold,
             events=len(es),mean_l1=groups[k]['emean'],max_l1=groups[k]['emax'],mean_latency_ticks=sum(r['wait'] for r in es)/len(es),
             max_latency_ticks=max(r['wait'] for r in es),mean_age_ticks=sum(r['age'] for r in es)/len(es),
             max_age_ticks=max(r['age'] for r in es))
    mat=stats(lambda e:True)
    assert mat==alarms[(*k,o)]
    out.update(mat,reads=sum(mat.values()),exact_positive=mat['tp']+mat['fn'],exact_negative=mat['tn']+mat['fp'],errors=mat['fn']+mat['fp'])
    stale=stats(lambda e:e['age']>0)
    out.update(stale_reads=sum(stale.values()),stale_tp=stale['tp'],stale_fp=stale['fp'])
    for d in [0,protocol['deadline_ticks']]:
        ok=sum(r['wait']<=d for r in es)
        mat=stats(lambda e:e['wait']<=d);late=stats(lambda e:e['wait']>d)
        prefix=f'due{d}_'
        extend=dict(events=ok,event_fraction=ok/len(es),late_events=len(es)-ok,
                    unavailable_reads=sum(late.values()),unavailable_exact_positive=late['tp']+late['fn'],
                    unavailable_reported_positive=late['tp']+late['fp'])
        out.update({prefix+k:v for k,v in {**mat,**extend}.items()})
    return out
summary={};compar=defaultdict(Counter);witness={}
for grp in groups:
    for o in offsets:summary[(*grp,o)]=summarize(grp,o)
ejobs=0
for r in get('summary'):
    k=(r['case'],int(r['n']),r['scheme'],r['policy'],F(r['threshold_offset']))
    expected=summary.pop(k)
    assert set(r)==set(expected)
    for key,v in expected.items():assert_eq_or_close(key,r[key],v)
    ejobs+=len(expected)
assert not summary
for case,n,scheme in itertools.product(protocol['cases'],protocol['grids'],schemes):
    for ra in [modes[:2],modes[2:]]:
        for left,right in itertools.combinations(ra,2):
            k0=case,n,scheme,left;k1=case,n,scheme,right
            if groups[k1]['emean']<groups[k0]['emean']:k0,k1=k1,k0
            data=[alarms[(*j,F(0))] for j in [k0,k1]]
            err=[j['fp']+j['fn'] for j in data]
            advantage=groups[k1]['emean']-groups[k0]['emean']
            group=case,n,scheme,terminals[k0]['steps']
            result=('tie_both' if err[0]==err[1] else 'tie_l1_only') if advantage<=1e-12 else ('tie_errors_only' if err[0]==err[1] else ('concordant' if err[0]<err[1] else 'reversals'))
            compar[group][result]+=1
            if result=='reversals':
                witness[(*group,k0[-1],k1[-1])]=dict(reads=sum(data[0].values()),exact_positive=data[0]['tp']+data[0]['fn'],exact_negative=data[0]['tn']+data[0]['fp'],
                    lower_mean_l1=groups[k0]['emean'],other_mean_l1=groups[k1]['emean'],l1_advantage=advantage,
                    lower_fp=data[0]['fp'],lower_fn=data[0]['fn'],other_fp=data[1]['fp'],other_fn=data[1]['fn'],extra_errors=err[0]-err[1])
counts=Counter()
for r in get('comparison_counts'):
    key=(r['case'],int(r['n']),r['scheme'],int(r['steps']))
    v=compar.pop(key)
    assert int(r['comparisons'])==sum(v.values())
    for k in ['reversals','concordant','tie_l1_only','tie_errors_only','tie_both']:
        assert_eq_or_close(k,r[k],v[k]);counts[k]+=v[k]
assert not compar
nt=0
for r in get('reversals'):
    key=(r['case'],int(r['n']),r['scheme'],int(r['steps']),r['lower_l1_policy'],r['other_policy'])
    for k,v in witness.pop(key).items():assert_eq_or_close(k,r[k],v)
    nt+=1
assert not witness
print('360 summary records; all',ejobs,'fields verified. Comparison outcomes:',dict(counts),'; complete witness rows',nt)


# Probe both inherited and R1 solvers directly after the independent reconstruction.
validate_original(root)
import observation_exact
field_count = 0
max_error = 0
for n in protocol['grids']:
    for spec in protocol['cases'].values():
        left, right, x0 = (F(spec[k]) for k in ('left', 'right', 'origin'))
        for tick in [0, *events, end]:
            second = F(tick, scale)
            expected = exact_profile(n, left, right, second, offset=x0*n/2)
            recorded = observation_exact.averages(n, left, right, x0, second)
            field_count += n
            max_error = max(max_error, max(abs(x-y) for x,y in zip(expected,recorded)))
assert max_error == 0
print('Exact archived cell-integral implementation:',field_count,'checks, max error',max_error)

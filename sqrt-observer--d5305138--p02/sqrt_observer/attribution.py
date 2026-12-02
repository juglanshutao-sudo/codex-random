"""Paired conditional posteriors for actual, represented and desired inputs."""
import csv
from fractions import Fraction
from itertools import combinations, permutations, product
from pathlib import Path

import mpmath as mp
import numpy as np

from .core import METHODS, Tracker
from .experiment import run_case, scenario
from .study import write_json


def lift(a):
    """Widen binary32 to binary64 exactly, then lift its binary value."""
    return mp.matrix(np.asarray(a,dtype=float).tolist())


def physical(model):
    x,F,H,L,G,V = (lift(model[k]) for k in ('x','F','H','L','G','V'))
    return x,F,H,L*L.T,G*G.T,V*V.T


def represented(t):
    D = mp.diag(list(lift(t.scale)))
    U = mp.diag([1/s for s in lift(t.scale)])
    C = lift(t.C)
    P = C*C.T if t.method=='qr' else C
    G,V = U*lift(t.G),lift(t.V)
    return U*lift(t.x),U*lift(t.F)*D,lift(t.H)*D,U*P*U,G*G.T,V*V.T


def posterior(parameters, observations):
    x,F,H,P,Q,R = parameters
    for z in observations:
        prior = F*P*F.T+Q
        B = H*prior
        S = B*H.T+R
        K = mp.matrix([list(mp.lu_solve(S,B[:,j])) for j in range(B.cols)])
        x = F*x
        x += K*(lift(z)-H*x)
        P = prior-K*B
        yield x,P,K


def psd(array):
    """Exact principal-minor check for this frozen <=3-state study only."""
    a=np.asarray(array)
    if not np.array_equal(a,a.T):
        return dict(valid=False,reason='asymmetric')
    for size in range(1,len(a)+1):
        for ix in combinations(range(len(a)),size):
            det=Fraction(0)
            for perm in permutations(ix):
                swaps=sum(left>right for i,left in enumerate(perm) for right in perm[i+1:])
                term=Fraction((-1)**swaps)
                for i,j in zip(ix,perm):
                    term *= Fraction.from_float(float(a[i,j]))
                det += term
            if det<0:
                return dict(valid=False,minor=list(ix),determinant=str(det))
    return dict(valid=True)


def difference(left,right):
    # lu_solve may return extra guard bits. mp.matrix subtraction negates its
    # right operand at context precision, even when both operands are identical.
    return mp.matrix([[mp.fsub(left[i,j],right[i,j],exact=True)
                       for j in range(left.cols)] for i in range(left.rows)])


def pieces(a,b,c):
    basis=max(mp.norm(a),mp.mpf('1e-30'))
    total=difference(c,a)
    result=dict(total=float(mp.norm(total)/basis),input=None,arithmetic=None,cosine=None,closure=None)
    if b is None:
        return result
    delta=difference(b,a)
    arith=difference(c,b)
    u,v=mp.norm(delta),mp.norm(arith)
    cosine=mp.fdot(list(delta),list(arith))/(u*v) if u and v else None
    result.update(input=float(u/basis),arithmetic=float(v/basis),
                  cosine=float(cosine) if cosine is not None else None,
                  closure=float(mp.norm(difference(difference(total,delta),arith))/basis))
    return result


def boundary():
    for i in range(1,100):
        L=np.array([[1,0],[i/100,0]],dtype=np.float32)
        if not psd(L@L.T)['valid']:
            model=dict(x=[0,0],F=[[1,0],[0,1]],H=[[1,0]],L=[[1,0],[i/100,0]],
                       G=[[0],[0]],V=[[1]])
            return model,np.zeros((16,1)),[1,1]
    raise ArithmeticError('predeclared grid contains no negative float32 Gram determinant')


def conditions():
    for r,e in product((.1,.001),(0,4)):
        model,z,_=scenario(.001,r,17,16)
        yield f'near-r{r}-e{e}',model,z,[10.**e,1,10.**-e]
    model=dict(x=[.25,-.5],F=[[1,.25],[0,1]],H=[[1,.5]],L=[[1,0],[0,.5]],
               G=[[.125],[.25]],V=[[.125]])
    yield 'common-dyadic',model,np.arange(-7,9).reshape(-1,1)/16,[1,1]
    yield 'singular-prior',*boundary()


def evaluate(label,model,z,scale,method,dtype):
    t=Tracker(model,method,dtype,scale)
    desired=physical(model)
    ideal=list(posterior(desired,z))
    # Original failure/acceptance path is authoritative. Replay its accepted prefix
    # to inspect encoded output bits before binary64 unit conversions in run_case.
    float_ref=[tuple(np.array(v.tolist(),float).reshape(-1) if i==0 else
                     np.array(v.tolist(),float) for i,v in enumerate(vals)) for vals in ideal]
    _,status=run_case(model,z,float_ref,method,dtype,scale)
    initial=dict(valid=True,reason='exact factor Gram') if method=='qr' else psd(t.C)
    target=represented(t) if initial['valid'] else None
    observed=z.astype(dtype)
    ref=list(posterior(target,observed)) if target else []
    info=dict(case=label,method=method,dtype=dtype,accepted=status['accepted'],
              failure=status['failure'],initial_psd=initial,
              stored={k:getattr(t,k).tolist() for k in ('x','F','H','C','G','V')},
              same_as_desired=None if not target else
              {**{k:a==b for k,a,b in zip(('x','F','H','P0','Q','R'),desired,target)},
               'observations':bool(np.array_equal(z,observed))})
    if method!='qr':
        info['temporary_gram_psd']={name:psd(g@g.T) for name,g in [('Q',t.G),('R',t.V)]}
    U=mp.diag([1/s for s in lift(scale)])
    rows=[]
    for index in range(status['accepted']):
        x,P,K,_=t.step(z[index])
        result=(U*lift(x),U*lift(P)*U,U*lift(K))
        for j,metric in enumerate(('state','cov','gain')):
            row=dict(case=label,method=method,dtype=dtype,step=index+1,metric=metric)
            rows.append({**row,**pieces(ideal[index][j],ref[index][j] if target else None,result[j])})
    return rows,info


def attribution(out):
    out=Path(out)
    out.mkdir(parents=True,exist_ok=True)
    rows,cases,inputs=[],[],{}
    with mp.workdps(90):
        for label,model,z,scale in conditions():
            inputs[label]=dict(model=model,z=z.tolist(),scale=scale)
            for dtype,method in product(('float32','float64'),METHODS):
                trace,info=evaluate(label,model,z,scale,method,dtype)
                cases.append(info)
                rows.extend(trace)
    write_json(out/'inputs.json',inputs)
    write_json(out/'cases.json',cases)
    with (out/'attribution.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0])
        w.writeheader()
        w.writerows(rows)
    valid=[v for v in rows if v['closure'] is not None]
    controls=[v for v in valid if v['case']=='common-dyadic']
    counts=[]
    for c in cases:
        for metric in ('state','cov','gain'):
            subset=[v for v in valid if all(v[k]==c[k] for k in ('case','method','dtype')) and v['metric']==metric]
            counts.append(dict(case=c['case'],method=c['method'],dtype=c['dtype'],metric=metric,
                               arithmetic_larger=sum(v['arithmetic']>v['input'] for v in subset),
                               equal=sum(v['arithmetic']==v['input'] for v in subset),paired=len(subset)))
    write_json(out/'dominance.json',counts)
    summary=dict(cases=len(cases),accepted_steps=sum(c['accepted'] for c in cases),
                 invalid_initial=sum(not c['initial_psd']['valid'] for c in cases),
                 production_stops=sum(bool(c['failure']) for c in cases),metric_rows=len(rows),
                 attributed_rows=len(valid),max_relative_closure=max(v['closure'] for v in valid),
                 dyadic_max_input=max(v['input'] for v in controls))
    write_json(out/'summary.json',summary)
    return summary

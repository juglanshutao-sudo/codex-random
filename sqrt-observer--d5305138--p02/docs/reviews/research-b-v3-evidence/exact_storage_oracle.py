"""Independent B V3 oracle: exact rational full joint-Gaussian conditioning.
No production high-precision recursion is used to compute the reference.
Fraction matrices encode every binary input/output bit; inversion is rational
Gauss-Jordan elimination of the entire observation covariance.
"""
from fractions import Fraction as Q
from pathlib import Path
import json
import numpy as np
import mpmath as mp
from sqrt_observer.core import Tracker, METHODS
from sqrt_observer.attribution import evaluate, posterior, physical, represented

OUT=Path(__file__).parent

def rat(a):
    v=np.asarray(a,dtype=float)
    if v.ndim==1:v=v[:,None]
    return np.array([[Q.from_float(float(x)) for x in row] for row in v],dtype=object)

def eye(n): return np.array([[Q(int(i==j)) for j in range(n)] for i in range(n)],dtype=object)
def inverse(a):
    n=len(a); m=np.concatenate((a.copy(),eye(n)),axis=1)
    for j in range(n):
        i=next(i for i in range(j,n) if m[i,j])
        m[[j,i]]=m[[i,j]]
        m[j]=m[j]/m[j,j]
        for i in range(n):
            if i!=j:m[i]=m[i]-m[i,j]*m[j]
    assert np.array_equal(m[:,:n],eye(n))
    return m[:,n:]

def params(model,t=None):
    if t is None:
        x,F,H,L,G,V=(rat(model[k]) for k in ('x','F','H','L','G','V'))
        return x,F,H,L@L.T,G@G.T,V@V.T
    x,F,H,C,G,V=(rat(getattr(t,k)) for k in ('x','F','H','C','G','V'))
    d=[Q.from_float(float(s)) for s in t.scale]
    D=np.diag(np.array(d,dtype=object)); U=np.diag(np.array([1/s for s in d],dtype=object))
    P=C@C.T if t.method=='qr' else C
    return U@x,U@F@D,H@D,U@P@U,U@G@G.T@U,V@V.T

def joint(a,z):
    x,F,H,P,Qn,R=a; n=len(x); m=len(H); count=len(z)
    powers=[eye(n)]
    for j in range(count):powers.append(powers[-1]@F)
    def cov(i,j):
        c=powers[i]@P@powers[j].T
        for s in range(1,min(i,j)+1):c=c+powers[i-s]@Qn@powers[j-s].T
        return c
    moments=[]
    for k in range(1,count+1):
        S=np.block([[H@cov(i,j)@H.T+(R if i==j else np.zeros((m,m),object))
                     for j in range(1,k+1)] for i in range(1,k+1)])
        cross=np.concatenate([cov(k,j)@H.T for j in range(1,k+1)],axis=1)
        W=cross@inverse(S)
        means=np.concatenate([H@powers[j]@x for j in range(1,k+1)],axis=0)
        obs=np.concatenate([rat(v) for v in z[:k]],axis=0)
        state=powers[k]@x+W@(obs-means)
        covariance=cov(k,k)-W@cross.T
        assert np.array_equal(covariance,covariance.T)
        moments.append((state,covariance,W[:,-m:]))
    return moments

def mpq(x): return mp.mpf(x.numerator)/x.denominator

def norm(a): return mp.sqrt(sum(mpq(v)**2 for v in a.flat))

def pieces_exact(a,b,c):
    denom=max(norm(a),mp.mpf('1e-30'))
    total=c-a
    result=dict(total=float(norm(total)/denom),input=None,arithmetic=None,cosine=None,closure=None)
    if b is not None:
        inp=b-a; ari=c-b
        assert np.array_equal(total,inp+ari)
        u,v=norm(inp),norm(ari)
        cos=sum(mpq(i)*mpq(j) for i,j in zip(inp.flat,ari.flat))/(u*v) if u and v else None
        result.update(input=float(u/denom),arithmetic=float(v/denom),
                      cosine=float(cos) if cos is not None else None,closure=0.)
    return result

inputs=json.loads(Path('evidence/attribution/inputs.json').read_text())
conditions=[]
for key in ('near-r0.001-e4','common-dyadic','singular-prior'):
    v=inputs[key]; conditions.append((key,v['model'],np.array(v['z'][:4]),v['scale']))
v=inputs['near-r0.1-e0']; conditions.append(('nonbinary-scale',v['model'],np.array(v['z'][:4]),[3.1,.7,1.3]))
model=dict(x=[.25,-.25],F=[[1,.25],[0,1]],H=[[1,.5]],L=[[0,0],[0,0]],G=[[1],[.09]],V=[[.5]])
conditions.append(('rank-one-process',model,np.array([[.2],[-.1],[.4],[.3]]),[1,1]))
records=[]; comparisons=0; maximum=mp.mpf(0); biggest_metric=0.; invalid=0
with mp.workdps(130):
    for label,model,z,scale in conditions:
        A=joint(params(model),z)
        for dtype in ('float32','float64'):
            for method in METHODS:
                tracker=Tracker(model,method,dtype,scale)
                spec=params(model,tracker)
                valid=True; det=None
                if method!='qr':
                    C=rat(tracker.C); n=len(C)
                    minors=[C[i,i] for i in range(n)]
                    minors += [C[i,i]*C[j,j]-C[i,j]*C[j,i] for i in range(n) for j in range(i+1,n)]
                    if n==3:
                        det=C[0,0]*(C[1,1]*C[2,2]-C[1,2]*C[2,1])-C[0,1]*(C[1,0]*C[2,2]-C[1,2]*C[2,0])+C[0,2]*(C[1,0]*C[2,1]-C[1,1]*C[2,0])
                        minors.append(det)
                    elif n==2:det=minors[-1]
                    valid=np.array_equal(C,C.T) and all(v>=0 for v in minors)
                B=joint(spec,z.astype(dtype)) if valid else None
                with mp.workdps(90):
                    rows,info=evaluate(label,model,z,scale,method,dtype)
                    highA=list(posterior(physical(model),z))
                    highB=list(posterior(represented(Tracker(model,method,dtype,scale)),z.astype(dtype))) if valid else None
                assert info['initial_psd']['valid']==valid
                if not valid:invalid+=1
                for source,ref in ((A,highA),(B,highB)):
                    if source is None:continue
                    for exact,approx in zip(source,ref):
                        for a,b in zip(exact,approx):
                            error=mp.sqrt(sum((mpq(a[i,j])-b[i,j])**2 for i in range(a.shape[0]) for j in range(a.shape[1])))/max(norm(a),mp.mpf('1e-30'))
                            maximum=max(maximum,error)
                            assert error<mp.mpf('1e-65'), (label,dtype,method,str(error))
                d=[Q.from_float(float(s)) for s in scale]; U=np.diag(np.array([1/s for s in d],object))
                for k in range(info['accepted']):
                    x,P,K,_=tracker.step(z[k]); C=(U@rat(x),U@rat(P)@U,U@rat(K))
                    assert all(v.dtype==np.dtype(dtype) for v in (x,P,K,tracker.C))
                    for j,metric in enumerate(('state','cov','gain')):
                        expected=pieces_exact(A[k][j],B[k][j] if valid else None,C[j]); actual=rows[3*k+j]
                        for field in ('total','input','arithmetic','cosine'):
                            a,b=actual[field],expected[field]
                            if b is None:assert a is None
                            else:
                                discrepancy=abs(a-b)/max(abs(b),1e-65)
                                biggest_metric=max(biggest_metric,discrepancy)
                                assert abs(a-b)<=max(abs(b)*3e-11,1e-65), (label,dtype,method,k,metric,field,a,b)
                        assert actual['closure'] is None if not valid else actual['closure']<1e-65
                        comparisons+=1
                tempdet=None
                if label=='rank-one-process' and method!='qr':
                    Qtmp=rat(tracker.G@tracker.G.T)
                    tempdet=Qtmp[0,0]*Qtmp[1,1]-Qtmp[0,1]*Qtmp[1,0]
                    if dtype=='float32':
                        assert tempdet<0
                        assert valid and all(r['input'] is not None for r in rows)
                if label=='common-dyadic':
                    assert all(a['input']==0 for a in rows)
                records.append(dict(case=label,dtype=dtype,method=method,accepted=info['accepted'],
                                    failure=info['failure'],valid_initial=valid,exact_initial_det=str(det) if det is not None else None,
                                    exact_temporary_Q_det=str(tempdet) if tempdet is not None else None))
                print(json.dumps(records[-1]),flush=True)
    result=dict(cases=len(records),independent_metric_comparisons=comparisons,
                maximum_reference_relative_error=mp.nstr(maximum,18),maximum_exported_metric_relative_difference=biggest_metric,
                invalid_initial_cases=invalid,all_passed=True,records=records)
(OUT/'exact-storage-results.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({k:v for k,v in result.items() if k!='records'},indent=2))

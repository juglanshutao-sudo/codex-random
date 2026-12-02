"""C's 110-digit joint-Gaussian batch oracle and actual storage/trajectory audit.

No production reference, attribution, study decision, or A/B review code is used.
Only the algorithm-under-test Tracker is imported for actual stored/output bits.
"""
from pathlib import Path
from fractions import Fraction
from itertools import combinations
import sys,json,csv,gzip,hashlib
import numpy as np
import mpmath as mp

HERE=Path(__file__).resolve().parent
PROJECT=HERE.parents[2]
sys.path.insert(0,str(PROJECT))
from sqrt_observer.core import Tracker

mp.mp.dps=110
def save(name,obj): (HERE/name).write_text(json.dumps(obj,indent=2,allow_nan=False)+'\n')
def matrix(a):
    a=np.asarray(a,float)
    return mp.matrix(a.tolist())
def norm(a): return mp.sqrt(mp.fsum(v*v for v in a))
def diff(a,b): return mp.matrix([[mp.fsub(a[i,j],b[i,j],exact=True) for j in range(a.cols)] for i in range(a.rows)])
def exact_det(a):
    if len(a)==1: return a[0][0]
    return sum((-1)**j*a[0][j]*exact_det([r[:j]+r[j+1:] for r in a[1:]]) for j in range(len(a)))
def psd(a):
    a=np.asarray(a)
    if not np.array_equal(a,a.T): return {'valid':False,'reason':'asymmetric'}
    for k in range(1,len(a)+1):
        for idx in combinations(range(len(a)),k):
            determinant=exact_det([[Fraction(float(a[i,j])) for j in idx] for i in idx])
            if determinant<0: return {'valid':False,'minor':list(idx),'exact_determinant':str(determinant)}
    return {'valid':True}

def solve_cholesky(S,B):
    L=mp.cholesky(S)
    N=S.rows; y=mp.zeros(N,B.cols); x=mp.zeros(N,B.cols)
    for j in range(B.cols):
        for i in range(N):
            y[i,j]=(B[i,j]-mp.fsum(L[i,k]*y[k,j] for k in range(i)))/L[i,i]
        for i in range(N-1,-1,-1):
            x[i,j]=(y[i,j]-mp.fsum(L[k,i]*x[k,j] for k in range(i+1,N)))/L[i,i]
    return x

def batch(parameters,z,steps):
    x0,F,H,P0,Q,R=parameters
    T=max(steps); n=len(x0); m=H.rows
    powers=[mp.eye(n)]
    for _ in range(T): powers.append(F*powers[-1])
    cov=[P0]
    for t in range(1,T+1):
        cov.append(powers[t]*P0*powers[t].T+sum((powers[j]*Q*powers[j].T for j in range(t)),mp.zeros(n)))
    def cross(i,j):
        return powers[i-j]*cov[j] if i>=j else cov[i]*powers[j-i].T
    observation_mean=mp.matrix([v for t in range(1,T+1) for v in H*powers[t]*x0])
    W=mp.zeros(m*T)
    for i in range(1,T+1):
        for j in range(1,T+1):
            block=H*cross(i,j)*H.T+(R if i==j else mp.zeros(m))
            for a in range(m):
                for b in range(m): W[(i-1)*m+a,(j-1)*m+b]=block[a,b]
    flattened=mp.matrix(np.asarray(z,float).reshape(-1).tolist())
    answer={}
    for t in steps:
        U=mp.zeros(n,t*m)
        for j in range(1,t+1):
            block=cross(t,j)*H.T
            for a in range(n):
                for b in range(m): U[a,(j-1)*m+b]=block[a,b]
        B=solve_cholesky(W[:t*m,:t*m],U.T).T
        mean=powers[t]*x0+B*(flattened[:t*m,:]-observation_mean[:t*m,:])
        posterior=cov[t]-B*U.T
        answer[t]=(mean,posterior,B[:,(t-1)*m:t*m])
    return answer

inputs=json.loads((HERE/'attribution/inputs.json').read_text())
cases=json.loads((HERE/'attribution/cases.json').read_text())
expected={tuple(r[k] for k in ('case','method','dtype','step','metric')):r for r in csv.DictReader((HERE/'attribution/attribution.csv').open())}
raw=[]; comparisons=[]; audits=[]; desired_cache={}; dyadic=[]
for c in cases:
    label,method,dtype=(c[k] for k in ('case','method','dtype'))
    inp=inputs[label]; model=inp['model']; z=np.asarray(inp['z']); scale=np.asarray(inp['scale'])
    t=Tracker(model,method,dtype,scale)
    assert all(np.array_equal(getattr(t,k),np.asarray(c['stored'][k])) for k in ('x','F','H','C','G','V'))
    D=mp.diag(scale.tolist()); inv=mp.diag([1/mp.mpf(float(v)) for v in scale])
    desired={k:matrix(model[k]) for k in ('x','F','H','L','G','V')}
    idealpars=(desired['x'],desired['F'],desired['H'],desired['L']*desired['L'].T,desired['G']*desired['G'].T,desired['V']*desired['V'].T)
    check={'valid':True,'reason':'exact factor Gram'} if method=='qr' else psd(t.C)
    assert check['valid']==c['initial_psd']['valid']
    steps=list(range(1,c['accepted']+1)) if label=='common-dyadic' else [s for s in (1,4,8,16) if s<=c['accepted']]
    if (label,tuple(steps)) not in desired_cache: desired_cache[label,tuple(steps)]=batch(idealpars,z,steps) if steps else {}
    ideal=desired_cache[label,tuple(steps)]
    if check['valid']:
        initial=matrix(t.C); initial=initial*initial.T if method=='qr' else initial
        represented=(inv*matrix(t.x),inv*matrix(t.F)*D,matrix(t.H)*D,inv*initial*inv,
                     inv*matrix(t.G)*matrix(t.G).T*inv,matrix(t.V)*matrix(t.V).T)
        same=all(a==b for a,b in zip(idealpars,represented)) and np.array_equal(z,z.astype(dtype))
        actual_model=ideal if same else batch(represented,z.astype(dtype),steps) if steps else {}
    else: actual_model={}; same=None
    trajectory=[]
    for step,sample in enumerate(z[:c['accepted']],1):
        x,P,K,v=t.step(sample)
        assert all(a.dtype==np.dtype(dtype) for a in (x,P,K,v,t.C))
        trajectory.append({'step':step,'encoded_x':x.tolist(),'encoded_P':P.tolist(),'encoded_K':K.tolist(),'innovation':v.tolist()})
        if step not in steps: continue
        actual=(inv*matrix(x),inv*matrix(P)*inv,inv*matrix(K))
        for metric,A,C in zip(('state','cov','gain'),ideal[step],actual):
            j=('state','cov','gain').index(metric); denominator=max(norm(A),mp.mpf('1e-30'))
            total=diff(C,A); values={'total':float(norm(total)/denominator),'input':None,'arithmetic':None,'cosine':None,'closure':None}
            if check['valid']:
                B=actual_model[step][j]; first=diff(B,A); second=diff(C,B)
                u,v=norm(first),norm(second)
                values.update(input=float(u/denominator),arithmetic=float(v/denominator),
                              cosine=float(mp.fsum(a*b for a,b in zip(first,second))/(u*v)) if u and v else None,
                              closure=float(norm(diff(diff(total,first),second))/denominator))
            exp=expected[label,method,dtype,str(step),metric]
            differences={}
            for key,value in values.items():
                other=float(exp[key]) if exp[key] else None
                assert (value is None)==(other is None),(label,method,dtype,step,metric,key,'missing mismatch')
                if value is not None:
                    differences[key]=abs(value-other)
                    if key not in ('closure','cosine'):
                        assert abs(value-other)<1e-9*max(abs(other),1e-25)+1e-65,(label,method,dtype,step,metric,key,value,other)
                    if key=='cosine': assert abs(value-other)<1e-9
            row={'case':label,'method':method,'dtype':dtype,'step':step,'metric':metric,**values,'difference_from_90digit_recursive_author_reference':differences}
            comparisons.append(row)
            if label=='common-dyadic': dyadic.append(row)
    raw.append({'case':label,'method':method,'dtype':dtype,'scale':scale.tolist(),'stored':c['stored'],'trajectory':trajectory})
    audits.append({'case':label,'method':method,'dtype':dtype,'selected_steps':steps,'actual_P0_PSD':check,'represented_model_equals_desired':same,'accepted':c['accepted'],'production_failure':c['failure']})
    print('audited',label,method,dtype,len(steps),'steps',flush=True)
save('raw-trajectories.json',raw)
save('batch-reference-comparisons.json',comparisons)
save('storage-audits.json',audits)

# Fresh legacy aggregations from raw per-step data, retaining normalized duplicates.
with gzip.open(HERE/'study/steps.csv.gz','rt') as f: legacy=list(csv.DictReader(f))
summary_cases=json.loads((HERE/'study/cases.json').read_text())
grouped={}
for row in legacy:
    key=tuple(row[k] for k in ('e','d','r','seed','dtype','coordinates','method'))
    grouped.setdefault(key,[]).append(row)
ratios={}
for coordinates,metric,threshold in [('raw','cov',10),('normalized','state',2)]:
    paired=[]
    for e in ('4','8'):
        for r in ('0.1','0.001'):
            for seed in ('17','29'):
                key=(e,'0.001',r,seed,'float32',coordinates)
                q,j=(np.median([float(row[metric]) for row in grouped[key+(m,)]]) for m in ('qr','joseph'))
                paired.append(float(j/q))
    ratios[coordinates]={'paired_ratios':paired,'median_ratio':float(np.median(paired)),'metric':metric,'threshold':threshold}
control={method:float(np.median([r['total'] for r in dyadic if r['dtype']=='float32' and r['method']==method and r['metric']=='cov'])) for method in ('qr','joseph','subtractive')}
invalid=[r for r in audits if not r['actual_P0_PSD']['valid']]
summary={'legacy_runs':len(summary_cases),'legacy_accepted_steps':len(legacy),'legacy_failures':sum(c['failure'] is not None for c in summary_cases),
         'legacy_hypotheses':ratios,'attribution_cases':len(cases),'attribution_raw_steps':sum(len(c['trajectory']) for c in raw),
         'independent_batch_metric_comparisons':len(comparisons),'independent_batch_precision_digits':110,
         'invalid_initial_cases':invalid,'invalid_initial_comparisons_total_only':sum(r['input'] is None for r in comparisons),
         'max_signed_closure':max(r['closure'] for r in comparisons if r['closure'] is not None),
         'dyadic_max_input':max(r['input'] for r in dyadic),'dyadic_float32_median_covariance_error':control,
         'QR_not_universally_best_counterexample_retained':control['joseph']<control['qr'],
         'raw_trajectory_sha256':hashlib.sha256((HERE/'raw-trajectories.json').read_bytes()).hexdigest(),'verdict':'pass'}
assert summary['dyadic_max_input']==0 and summary['max_signed_closure']<1e-65
save('independent-summary.json',summary)
print(json.dumps(summary,indent=2),flush=True)

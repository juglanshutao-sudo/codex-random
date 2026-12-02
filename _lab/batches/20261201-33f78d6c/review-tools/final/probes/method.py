from pathlib import Path
import collections,csv,subprocess,sys,math,json,gzip,itertools
import numpy as np
from scipy.signal import lombscargle
from scipy.stats import binomtest, linregress, theilslopes
from fractions import Fraction as F
root=Path.cwd()
def table(path): return list(csv.DictReader(path.open()))
def p01():
    pdir=next(root.glob('pulse*'))
    xx=[0,.4,1.3,1.8,2.6,3.9]; yy=[1,-1,.5,-.25,.125,.3]
    for name,s in [('unit',1),('large',1e308)]:
        path=root/(name+'.csv'); out=root/(name+'-spectrum.csv')
        with path.open('w') as f:
            w=csv.writer(f); w.writerow(['time_days','value']); w.writerows(zip(xx,[v*s for v in yy]))
        op=subprocess.run([sys.executable,str(pdir/'pulse.py'),str(path),'--spectrum',str(out)],capture_output=True,check=True,text=True)
        assert not op.stderr
        print(name,[v['peak'] for v in json.loads(op.stdout)['methods'].values()])
    sp=lambda name: np.loadtxt(root/(name+'-spectrum.csv'),delimiter=',',skiprows=1)
    print('all numerical spectrum columns max absolute change',np.abs(sp('unit')-sp('large')).max(axis=0))
    g=collections.defaultdict(list)
    for r in table(root/'s01/observations.csv'): g[(r['group'],r['seed'],r['jitter'])].append((float(r['time_days']),float(r['value'])))
    tab=collections.defaultdict(collections.Counter); grid=np.arange(10,491)/200
    for r in table(root/'s01/paired_trials.csv'):
        t,y=np.array(g[(r['group'],r['seed'],r['jitter'])]).T
        theta=2*np.pi*grid
        peaks=[grid[np.argmax(lombscargle(t,y,theta,floating_mean=True))], grid[np.argmax(abs(np.exp(1j*t[:,None]*theta).T@(y-y.mean())))]]
        assert peaks==[float(r['floating_peak']),float(r['centered_peak'])]
        recovered=[abs(f-float(r['truth']))<=(.5/np.ptp(t)) for f in peaks]
        assert recovered==[r['floating_class']=='recovered',r['centered_class']=='recovered']
        tab[r['group'],r['jitter']][tuple(recovered)]+=1
    for r in table(root/'s01/paired_counts.csv'):
        obs=[tab[r['group'],r['jitter']][x] for x in ((1,1),(1,0),(0,1),(0,0))]
        assert obs==[int(r[k]) for k in ('both','only_floating','only_centered','neither')]
        assert abs(binomtest(obs[1],obs[1]+obs[2]).pvalue-float(r['exact_p_two_sided']))<1e-13
    print('496/496 SciPy/direct Fourier peak pairs and six paired tests')
def p02():
    raw=table(root/'r02/stress_cases.csv')
    mx=np.zeros(3); counts=collections.Counter()
    for r in raw:
        n=int(r['cells']); phase=float(r['phase']); T=float(r['time']); a=float(r['speed']); c=float(r['actual_cfl'])*np.sign(a); steps=int(r['steps'])
        def F(x):
            if r['shape']=='sine':return .5*x+.45*np.sin(2*np.pi*x)/(2*np.pi)
            return np.floor(x)*.25+np.clip((x%1)-.25,0,.25)
        def avg(time):
            u=np.arange(n+1)/n-(phase%n)/n-(a*time)%1
            return np.diff(F(u))*n
        u=avg(0); v=u.copy(); w=u.copy(); target=avg(T)
        for st in range(steps):
            w=w-c/2*(np.roll(w,-1)-np.roll(w,1))+c**2/2*(np.roll(w,-1)-2*w+np.roll(w,1))
            v=v-abs(c)*(v-np.roll(v,int(np.sign(c))))
        diff=[abs(abs(v-target).mean()-float(r['upwind_l1'])),abs(abs(w-target).mean()-float(r['lw_l1'])),abs(max(0,w.max()-u.max(),u.min()-w.min())-float(r['lw_final_excess']))]
        mx=np.maximum(mx,diff);counts[(r['label'],r['shape'],r['win'])]+=1
    print('55 independent local LW/upwind integrations: max delta upwindL1, LWL1, LWexcess',mx)
    print('odd-grid hats passing',counts['odd_grid','hat','True'],'/24; sine',counts['odd_grid','sine','True'])
    print('ties',[(r['label'],r['upwind_l1'],r['minmod_l1'],r['ratio']) for r in raw if 'tie' in r['label']])
    print('failed hats CFL', [r['actual_cfl'] for r in raw if r['label']=='odd_grid' and r['win']=='False'])
def p03():
    xs=np.arange(0,400,10); q=np.arange(5,400,10); ytrue=1.000040*q+.125; bases=collections.defaultdict(list)
    with gzip.open(root/'r03/anchors.csv.gz','rt') as f:
        for r in csv.DictReader(f):
            if r['condition']=='clean': bases[r['seed']].append(float(r['observed_b_s']))
    mx=np.zeros(3); values=collections.defaultdict(list); locs={}
    for r in table(root/'signs.csv'):
        shifts=np.array([{'-':-.05,'+':.05,'.':0}[s] for s in r['sign_mask']])
        nz=tuple(np.where(shifts!=0)[0]); key=(r['design'],r['seed'])
        assert len(nz)==24 and nz==locs.setdefault(key,nz)
        y=np.array(bases[r['seed']]) if r['seed'] else (1.000040*xs+.125)
        y+=shifts
        m=linregress(xs,y) if r['method']=='ols' else theilslopes(y,xs,method='joint')
        z=np.array([1000*np.mean(abs(m.slope*q+m.intercept-ytrue)),1000*(m.intercept-.125),1e6*(m.slope-1)])
        orig=np.array([float(r[t]) for t in ('mae_ms','offset_error_ms','skew_ppm')]); mx=np.maximum(mx,abs(z-orig))
        values[(r['design'],r['sign_assignment'],r['method'])].append(z)
    print('390 independent fits: max delta MAE_ms, intercept_ms, skew_ppm',mx)
    for k,v in values.items():
        if k[0]=='paired_jitter' or k[1]=='balanced': print(k,np.median(np.array(v),axis=0))
def p04():
    d=root/'s04'; N=(480,360,240,120); R=tuple(x-4 for x in N)
    budget=48; base=(F(1,48)-F(1,1200))*F(600*600,1200*1199)
    def var(size,k):return F(k*(size-k),size*(size-1))
    def alloc(sizes,s2,b):
        n=[1]*4
        while sum(n)<b:
            scores=[(F(M*M,m*(m+1))*ss,-F(m,M),-i) for i,(M,ss,m) in enumerate(zip(sizes,s2,n)) if m<M]
            n[-max(scores)[2]]+=1
        return n
    prop=alloc(R,[1]*4,32); fixed=alloc(N,[1]*4,48)
    def ratio(q, sizes, K):
        return sum(F(M,1200)**2*(F(1,n)-F(1,M))*var(M,k) for M,k,n in zip(sizes,K,q))/base
    total,paid,pzero,rzero=map(F,[0,0,0,0])
    for hits in itertools.product(range(5),repeat=4):
        p=math.prod(F(math.comb(m//2,j)*math.comb(m//2,4-j),math.comb(m,4)) for m,j in zip(N,hits))
        ss=[F(j*(4-j),12) for j in hits]
        ns=alloc(R,ss if any(ss) else [1]*4,32)
        K=tuple(n//2-j for n,j in zip(N,hits)); risk=ratio(ns,R,K)
        total+=p*risk; paid+=p*ratio(prop,R,K)
        if 0 in ss:pzero+=p; rzero+=p*risk
    vals=[total,paid,ratio(fixed,N,[x//2 for x in N]),pzero,rzero/total]
    r=next(r for r in table(d/'binary_risk.csv') if r['case']=='homogeneous')
    print('exact 625-state oracle',list(map(float,vals)))
    assert np.allclose(list(map(float,vals)),[float(r[t]) for t in ('exact_adaptive_ratio','exact_paid_proportional_ratio','exact_fixed_proportional_ratio','any_zero_sd_probability','share_of_risk_from_zero_sd_states')],rtol=1e-14)
    with gzip.open(d/'homogeneous-draws.csv.gz','rt') as f: ratios=np.array([float(z['estimate'])**2/(4*float(base)) for z in csv.DictReader(f)])
    print('5000 rows, MSE ratio and SE',len(ratios),ratios.mean(),ratios.std(ddof=1)/np.sqrt(len(ratios)))
    delta=0
    for r in table(d/'miss_intervals.csv'):
        lo,hi=binomtest(int(r['misses']),int(r['reps'])).proportion_ci()
        delta=max(delta,abs(lo-float(r['cp_lo95'])),abs(hi-float(r['cp_hi95'])))
    print('4 binomial CIs, max delta',delta)
if __name__=='__main__': globals()[sys.argv[1]]()

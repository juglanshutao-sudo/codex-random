from collections import Counter, defaultdict
import csv, gzip, itertools, math, statistics, sys
from pathlib import Path
from fractions import Fraction
import numpy as np
from scipy import stats
root=Path.cwd()
def read(p):
    with (gzip.open(p,'rt') if p.suffix=='.gz' else p.open()) as f:
        return list(csv.DictReader(f))
def p01():
    p=next(root.glob('pulse-*'))/'data'
    records=read(p/'trials.csv')
    for j,s in [(0.03,.90),(.30,.90)]:
        d={(int(r['seed']),r['method']):r['class']=='recovered' for r in records if (float(r['jitter']),float(r['sigma']),float(r['bias']))==(j,s,5.)}
        pairs=Counter((d[i,'floating_ls'],d[i,'centered_fourier']) for i in range(1001,1025))
        print(j,pairs)
    grid=np.arange(10,491)/200
    # SciPy implements generalized LS; Fourier control uses direct complex exponentials.
    def success(seed):
        rng=np.random.default_rng(seed)
        days=np.sort(rng.choice(30,20,replace=False))
        t=days+.03*rng.uniform(-1,1,20)
        freq=rng.uniform(.6,.82)
        y=5+np.sin(2*np.pi*freq*t+rng.uniform(0,2*np.pi))+.9*rng.standard_normal(20)
        ls=stats_lomb(t,y,2*np.pi*grid,floating_mean=True)
        ft=abs(np.exp(2j*np.pi*grid[:,None]*t)@(y-y.mean()))**2
        return tuple(abs(grid[np.argmax(s)]-freq)<=.5/np.ptp(t) for s in (ls,ft))
    from scipy.signal import lombscargle as stats_lomb
    for seeds in [range(1001,1025),range(5001,5097)]:
        counts=Counter(map(success,seeds))
        print('seed',seeds.start,seeds.stop-1,'LS/FT outcome',counts,'gain',counts[True,False]-counts[False,True])
def p02():
    p=next(root.glob('stencil-*'))
    rows=read(p/'evidence/cases.csv')
    smooth=[r for r in rows if r['shape']=='sine' and r['method']=='upwind']
    err=[]
    for r in smooth:
        n=int(r['cells']);steps=int(r['steps']); c=float(r['actual_cfl']);sgn=np.sign(float(r['speed']))
        theta=2*np.pi/n
        q0=.45*np.sinc(1/n)*np.exp(1j*theta*(np.arange(n)+.5-float(r['phase'])))
        fac=1-c+c*np.exp(-1j*sgn*theta)
        expected=np.mean(abs((q0*(fac**steps-np.exp(-2j*np.pi*float(r['speed'])*float(r['time'])))).real))
        err.append(abs(expected-float(r['l1'])))
    print('spectral oracle',len(err),max(err))
    sys.path.insert(0,str(p))
    from transport import Case,solve
    for shape,n,c,d,phase,t in [('hat',64,.5,1,0.,1/128),('hat',64,.5,-1,0.,1/128),('hat',127,.7,-1,.25,.413),('sine',127,.7,-1,.25,.413)]:
        vals=[solve(Case(shape,n,c,d,phase,t),m)[1]['l1'] for m in ('upwind','minmod')]
        print(shape,n,d,t,vals,vals[1]/vals[0] if vals[0] else 'undefined')
def p03():
    p=next(root.glob('clock-*'))/'evidence'
    anchors=defaultdict(list)
    for r in read(p/'anchors.csv.gz'):
        anchors[int(r['seed']),r['condition']].append((float(r['a_s']),float(r['observed_b_s'])))
    targets=read(p/'queries.csv')
    xq=np.array([float(r['a_s']) for r in targets]); yq=np.array([float(r['true_b_s']) for r in targets])
    err={}; rows=read(p/'trials.csv'); delta=[]
    for r in rows:
        k=int(r['seed']),r['condition']; x,y=np.array(anchors[k]).T
        fit=stats.theilslopes(y,x,method='joint') if r['method']=='ts' else stats.linregress(x,y)
        v=1000*np.mean(abs(fit.intercept+xq*fit.slope-yq))
        delta.append(abs(v-float(r['mae_ms'])));err[k,r['method']]=v
    print('models',len(delta),'max MAE difference ms',max(delta))
    for c in ['clean','sparse','majority']:
        ts,ols=([err[(s,c),m] for s in range(64)] for m in ['ts','ols'])
        print(c,np.median(ts),np.median(ols),np.median(np.array(ts)/ols),sum(x<y for x,y in zip(ts,ols)))
    print('same-bias pairs of 780:',[math.comb(k,2)+math.comb(40-k,2) for k in (8,24)])
def p04():
    p=next(root.glob('strata-*'))/'evidence/main'
    pop=read(p/'census.csv'); raw=read(p/'draws.csv.gz')
    for lab in ['clean','shuffled']:
        sizes=tuple(sum(int(r[lab])==h for r in pop) for h in range(4))
        events=tuple(sum(int(r['rare']) for r in pop if int(r[lab])==h) for h in range(4))
        rem=[n-4 for n in sizes]; print(lab,'events',events)
        for budget in [48,192]:
            mse=0.;pmiss=0.
            for pilot in itertools.product(*(range(min(4,k)+1) for k in events)):
                prob=math.prod(math.comb(k,j)*math.comb(n-k,4-j)/math.comb(n,4) for n,k,j in zip(sizes,events,pilot))
                if not any(pilot): pmiss+=prob
                a=[Fraction(j*(4-j),12) for j in pilot]
                if not any(a): a=[1]*4
                c=[1]*4
                for _ in range(budget-16-4):
                    i=min((i for i in range(4) if c[i]<rem[i]),key=lambda i:(-Fraction(rem[i]**2*a[i], c[i]*(c[i]+1)), Fraction(c[i],rem[i]),i))
                    c[i]+=1
                vs=sum((R/1200)**2*(1/m-1/R)*(k-j)*(R-k+j)/(R*(R-1)) for R,m,k,j in zip(rem,c,events,pilot))
                mse+=prob*vs
            srs=(1/budget-1/1200)*(6*(1200-6)/(1200*1199))
            cell=[r for r in raw if (r['outcome'],r['labels'],int(r['budget']),r['method'])==('rare',lab,budget,'pilot')]
            obs=[float(r['pilot_events'])==0 for r in cell]
            ci=stats.binomtest(sum(obs),len(obs)).proportion_ci()
            est=np.mean([(float(r['estimate'])-float(r['truth']))**2/srs for r in cell])
            print(budget,'prob(miss)',pmiss,'obs(miss)',sum(obs),'exact 95% binom CI',ci,'MC,exact risk',est,mse/srs)
if __name__=='__main__':
    globals()[sys.argv[1]]()

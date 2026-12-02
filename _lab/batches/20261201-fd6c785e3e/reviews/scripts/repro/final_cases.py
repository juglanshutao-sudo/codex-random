"""V3 counterchecks. Run: python -B final_cases.py archive-root."""
from fractions import Fraction as F
from functools import lru_cache
from io import StringIO
from itertools import product
import json
import math
from pathlib import Path
import random
import subprocess
import sys

import numpy as np
from scipy.special import lambertw, ndtr
from scipy.stats import kstwo

root = Path(sys.argv[1]).resolve()

def project(i):
    return next(root.glob(f"*--fd6--p{i:02}"))

def setup(i):
    sys.path.insert(0, str(project(i)))

def cli(i, *args):
    return subprocess.run([sys.executable, "-B", *args], cwd=project(i), capture_output=True,text=True)

def sign(lo,hi):
    if lo>0: return "positive"
    if hi<0: return "negative"
    if lo==hi==0: return "zero"
    return "abstain"


def test_mix():
    setup(1)
    from rates import load_table
    from mixture import target_mixture
    rng=random.Random(109)
    nprobes=0
    threshold_pairs=set()
    for _ in range(80):
        initial=[rng.randrange(1,21),rng.randrange(1,21),rng.randrange(2)]
        second=[rng.randrange(2),rng.randrange(1,61),rng.randrange(1,61)]
        cells=[None if rng.random()<.39 else F(rng.randrange(6),5) for _ in range(6)]
        lines=["stratum,weight,a_events,a_total,b_events,b_total"]
        for i in range(3):
            fields=[str(i),str(initial[i])]
            for value in (cells[i], cells[3+i]):
                fields.extend(("0","0") if value is None else (str(value.numerator),str(value.denominator)))
            lines.append(",".join(fields))
        rows=load_table(StringIO("\n".join(lines)))
        mixing=target_mixture(rows,StringIO("stratum,weight\n"+"\n".join(f"{i},{second[i]}" for i in (2,1,0))))
        def brute(t):
            w=[(1-t)*F(a,sum(initial))+t*F(b,sum(second)) for a,b in zip(initial,second)]
            values=[sum(w[i]*(v[i]-v[i+3]) for i in range(3)) for v in
                    product(*[(0,1) if x is None else (x,) for x in cells])]
            return min(values),max(values)
        roots={F(0),F(1)}
        for z0,z1 in zip(brute(0),brute(1)):
            if z1!=z0 and 0 < -z0/(z1-z0) < 1: roots.add(-z0/(z1-z0))
        assert sorted(roots)==mixing["breakpoints"]
        for p in mixing["at_breakpoints"]:
            lo,hi=brute(p["t"])
            assert (lo,hi,sign(lo,hi))==(p["lower"],p["upper"],p["sign"]); nprobes+=1
        for p in mixing["open_segments"]:
            for k in (1,2,7,8):
                t=(p["left"]*(9-k)+p["right"]*k)/9
                assert sign(*brute(t))==p["sign"]; nprobes+=1
        threshold_pairs.add(len(roots))
    # Independent witness where a presence of a completely missing stratum
    # opens a genuine interval between positive and negative certified regions.
    rows=load_table(StringIO("stratum,weight,a_events,a_total,b_events,b_total\nA,9,0,1,1,1\nB,0,1,1,0,1\nU,1,0,0,0,0"))
    r=target_mixture(rows,StringIO("stratum,weight\nB,90\nA,0\nU,10"))
    assert r["breakpoints"]==[0,F(4,9),F(5,9),1]
    assert [s["sign"] for s in r["open_segments"]]==["negative","abstain","positive"]
    print("P01 new mixtures=80 independent point/interior probes",nprobes,"random knot counts",sorted(threshold_pairs),
          "dual crossing", r["breakpoints"])


def test_markov():
    setup(2)
    from dependence import stress
    # Compute flags once, exactly, via the two-sided binomial tails and the
    # pathwise Jeffreys predictive product for the canonical path.
    alpha=F(1,8); looks=[2,5,8,10]
    @lru_cache(maxsize=None)
    def exclude(p,n,s):
        weights=[math.comb(n,k)*p**k*(1-p)**(n-k) for k in range(n+1)]
        cp=min(sum(weights[:s+1]),sum(weights[s:])) < alpha/2
        m=F(1)
        for j in range(n):
            identical=j if j<s else j-s
            m*=F(2*identical+1,2*(j+1))
        return cp, alpha*m>p**s*(1-p)**(n-s)
    worst=0.
    for p,rho in [(F(3,8),F(-3,5)),(F(3,8),F(2,3)),(F(1,2),F(-1)),(F(1,2),F(1))]:
        tally=[F(0),F(0)]
        for seq in product((0,1),repeat=10):
            mass=p if seq[0] else 1-p
            for prev,obs in zip(seq,seq[1:]):
                q=(1-rho)*p+rho*prev
                mass*=q if obs else 1-q
            flags=[exclude(p,n,sum(seq[:n])) for n in looks]
            for j in range(2):
                if any(x[j] for x in flags): tally[j]+=mass
        got=stress(p,rho,float(alpha),looks)
        err=max(abs(float(x)-got[k]) for x,k in zip(tally,["cp_ever","mixture_ever"]))
        assert err<1e-14
        worst=max(worst,err)
        print("P02",p,rho,"CP/mix",*[round(float(x),12) for x in tally])
    for rho,code in [("-.03092783505154639",0),("-.0309278350515464",2)]:
        got=cli(2,"dependence.py","--p",".03","--rho",rho,"--horizon","15","--first","15")
        assert got.returncode==code
    print("P02 max exact-path absolute discrepancy",worst,"decimal transition neighbors accepted/rejected")


def test_counts():
    setup(3)
    from likelihood import count_pmf, matched_rates, risk
    # Draw Poisson counts in [-1,T], then uniformly placed ordered arrivals.
    # Silence windows extend back at most one unit. No time-step approximation.
    t=4.4; a=.42; N=30000
    xs=[.5,-lambertw(-.5*math.exp(-.5),-1).real]
    fpmfs=[np.array(count_pmf(v,t),float) for v in matched_rates(a)]
    choose_high=fpmfs[1]>fpmfs[0]
    observed_error=0
    for idx,(scale,x) in enumerate(product((1.,a),xs)):
        rng=np.random.default_rng(50981+idx)
        model_rate=x*scale*math.exp(-x*scale)
        theoretical=np.array(count_pmf(model_rate,t),float)
        counts=[]
        for total in rng.poisson(x*scale*(t+1),size=N):
            times=np.sort(rng.uniform(-1,t,size=total))
            detected=(times>=0) & (np.diff(times,prepend=-math.inf)>=1)
            counts.append(detected.sum())
        hist=np.bincount(counts,minlength=len(theoretical))/N
        d=np.max(np.abs(np.cumsum(hist)-np.cumsum(theoretical)))
        assert d<math.sqrt(math.log(800)/(2*N))
        if scale==a:
            observed_error+=int(sum(choose_high[counts]!=(x==xs[1])))
        print("P03 stationary Poisson fresh",round(x,6),scale,"CDF sup diff",round(d,7))
    prediction=float(risk(*fpmfs))
    actual=observed_error/(2*N)
    assert abs(prediction-actual)<.012
    for a,valid in [(".35",False),(".34999999999999999999",True),(".35000000000000000001",False)]:
        proc=cli(3,"eclipse.py","infer","--open-count","2","--open-time","6",
                  "--filtered-count","7","--filtered-time","60","--nominal",a)
        ans=json.loads(proc.stdout)["dual"]
        assert (ans["status"]=="ok")==valid
        print("P03 boundary",a,ans)
    print("P03 filtered error theoretical",prediction,"observed",actual,"wrong",observed_error,"of",2*N)


def test_phases():
    setup(4)
    from phase_envelope import bounds,Z
    rng=np.random.default_rng(7604)
    worst_max=worst_min=0.
    phi=np.arange(24000)/24000
    count=0
    for h in list(10**rng.uniform(-1.,1.3,14))+[4.,2.]:
        for method in ("inverse","expanded"):
            rad=float(Z)+(h/2 if method=="expanded" else 0)
            pmass=np.zeros(phi.size)
            for k in range(-math.ceil(rad/h)-2,math.ceil(rad/h)+3):
                z=(k-phi)*h
                pmass+=np.where(abs(z)<=rad,ndtr(z+h/2)-ndtr(z-h/2),0)
            model=bounds(h,method)
            gap=min(pmass)-model["coverage_infimum"]
            uppergap=model["coverage_maximum"]-max(pmass)
            assert gap>=-2e-14 and gap<h/(24000*math.sqrt(2*math.pi))+1e-14
            assert abs(uppergap)<2e-14
            worst_max=max(worst_max,abs(uppergap));worst_min=max(worst_min,gap);count+=phi.size
    limit=2*float(Z)
    for h in (math.nextafter(limit,0),limit,math.nextafter(limit,math.inf)):
        got=bounds(h,"inverse")
        # At exact phase 1/2 both nearest grid points are h/2 away. Use
        # rational comparison instead of rounding prior to the closed-set test.
        zero=F(h)/2>Z
        assert zero==(got["coverage_infimum"]==0)
        print("P04 threshold",repr(h),got["coverage_infimum"],got["zero_coverage_phase_fraction"])
    print("P04 mesh points",count,"max mesh minus infimum",worst_min,"max upper discrepancy",worst_max)

for fn in (test_mix,test_markov,test_counts,test_phases):
    fn()

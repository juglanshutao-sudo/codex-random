"""Recheck final project files and numerical claims without modifying project trees."""
import csv
import gzip
import hashlib
import io
import itertools
import json
import math
import os
import platform
import statistics
import subprocess
import sys
from collections import Counter, defaultdict
from decimal import Decimal
from fractions import Fraction as F
from pathlib import Path

import numpy as np
import scipy
from scipy.stats import binom

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[4]
COMMIT = "3ed95dd6ff5fbd7c046d0afeb12586e3b54c3364"
TREES = {
    "P01": ("stop-count", "2991e40f47c31607a8b5b2fe6df8957b2afae551"),
    "P02": ("pairflip-ledger", "06a804722f1799ac76fb2c922e152053a9db65ee"),
    "P03": ("count-canopy", "fef2a31ac947141b2c9a41f09904b942cd79a593"),
    "P04": ("period-braid", "bb8b85979eb969d97a5de6423e3841dc451e5a2e"),
}


def tree_hash(path):
    def obj(kind, data):
        return hashlib.sha1(kind + b" " + str(len(data)).encode() + b"\0" + data).digest()
    entries = []
    for p in path.iterdir():
        if p.name=="__pycache__":
            continue
        if p.is_dir():
            name, mode, oid = p.name.encode()+b"/", b"40000", tree_hash(p)
        elif p.is_file() and not p.is_symlink():
            name = p.name.encode()
            mode = b"100755" if os.access(p,os.X_OK) else b"100644"
            oid = obj(b"blob",p.read_bytes())
        else:
            raise AssertionError(p)
        entries.append((name, mode+b" "+name.rstrip(b"/")+b"\0"+oid))
    return obj(b"tree",b"".join(record for _,record in sorted(entries)))


def table(p):
    with (gzip.open(p,"rt") if p.suffix==".gz" else p.open()) as f:
        return list(csv.DictReader(f))


def output(src,*args):
    return subprocess.check_output([sys.executable,"-B","run.py",*map(str,args)],cwd=src,text=True)


def p01(src):
    extreme=json.loads(output(src,"case","inverse","--p","1e-310","--r",3,"--limit",3))
    cost=extreme["summary"]["mean_trials"]
    assert isinstance(cost,str) and Decimal(cost)==Decimal("3e310")
    print("extreme input r=L=3, p=1e-310 CLI mean_trials =",repr(cost),"type =",type(cost).__name__)
    records=table(src/"data/matched.csv")
    states=table(src/"data/matched-states.csv.gz")
    by=defaultdict(list)
    for row in states:
        by[row["design"],row["r"],row["cap"],row["p"]].append(row)
    errs=defaultdict(float)
    for row in records:
        design,r,cap,p = row["design"],int(row["r"]),row["cap"],F(row["p"])
        # Exact survival sum E[T]=sum_t P(T>t) from a fixed-length prefix.
        E = (r/p if design=="inverse" else
             sum(sum(math.comb(t,h)*p**h*(1-p)**(t-h) for h in range(min(t+1,r))) for t in range(int(cap))))
        low,hi=math.floor(E),math.ceil(E)
        w = E-low
        assert (low,hi)==(int(row["n_low"]),int(row["n_high"]))
        calibrated={low:F(1)} if low==hi else {low:1-w,hi:w}
        estimates=defaultdict(float)
        for s in by[design,row["r"],cap,row["p"]]:
            n,k,prob=int(s["t"]),int(s["k"]),float(p)
            mass = F(math.comb(n,k))*p**k*(1-p)**(n-k)*calibrated[n]
            assert math.isclose(float(mass),float(s["mixed_mass"]),rel_tol=9e-14,abs_tol=1e-310)
            cp=(binom.cdf(k,n,prob)>=.025 and binom.sf(k-1,n,prob)>=.025)
            half=statistics.NormalDist().inv_cdf(.975)*math.sqrt((k/n)*(1-k/n)/n)
            wald = max(0,k/n-half)<=prob<=min(1,k/n+half)
            estimates["cover_fixed_cp"] += float(mass)*cp
            estimates["cover_wald"] += float(mass)*wald
        estimates.update(prob_high=float(w),target_cost=float(E),mse_proportion=float(p*(1-p)*sum(v/n for n,v in calibrated.items())))
        for name,v in estimates.items():
            err=abs(float(row[name])-v)
            errs[name]=max(errs[name],err)
            assert math.isclose(float(row[name]),v,rel_tol=1e-12,abs_tol=2e-14),(row,name,v)
        if (design,r,cap,p)==("capped",3,"12",F(1,2)):
            print("same expected cost witness",E,"mix",calibrated,"MSE",estimates["mse_proportion"])
    print("54 matched schemes and 1194 state weights checked:",len(records),len(states),"max abs errors",dict(errs))


def pairings(indices):
    if not indices:
        yield ()
        return
    first=indices[0]
    for j in range(1,len(indices)):
        for rest in pairings(indices[1:j]+indices[j+1:]):
            yield ((first,indices[j]),)+rest


def p02(src):
    dist=table(src/"evidence/distribution.csv")
    off=[r for r in dist if int(r["paired_count"])==0]
    assert len(off)==50 and all(r["paired_reachable"]=="False" and not r["paired_p"] and not r["balanced_p"] for r in off)
    assert all(r["paired_reachable"]=="True" and r["paired_p"] and r["balanced_p"] for r in dist if int(r["paired_count"]))
    tie=next(r for r in dist if r["case"]=="ties")
    spec=json.loads((src/"examples/matchings.json").read_text())
    for alpha,stable in (("1",1),("1/20",0)):
        pair=[[4,4]]*2
        tmp=HERE/"P02"/"final_tied_observation.json"
        tmp.write_text(json.dumps({"pairs":pair,"treated":["L","R"]})+"\n")
        got=json.loads(output(src,"inspect",tmp,"--alpha",alpha))
        assert all(F(v)==stable for v in got["sharp_null_rejection_rates"].values())
    print("unattainable rows",len(off),"of",len(dist),"all with blank observation p; legal tied score p=",tie["paired_p"],"alpha=1/20 and 1 sizes=0,1")
    structure=table(src/"evidence/matching-structures.csv")
    marg=table(src/"evidence/matching-marginals.csv")
    scores=table(src/"evidence/matching-scores.csv")
    for name,values in spec["pools"].items():
        m=len(values)//2
        group=Counter(tuple(sorted(tuple(sorted((values[i],values[j]))) for i,j in pairs))
                      for pairs in pairings(tuple(range(2*m))))
        balanced=Counter(2*sum(values[i] for i in subset)-sum(values) for subset in itertools.combinations(range(2*m),m))
        tail=lambda h,s: F(sum(n for v,n in h.items() if abs(v)>=abs(s)),h.total())
        alphas=list(map(F,spec["alphas"]))
        actual_by={}
        for form in group:
            actual_by[form]=Counter(sum((1 if b else -1)*(l-r) for (l,r),b in zip(form,bits))
                                    for bits in itertools.product((0,1),repeat=m))
        risk=defaultdict(Counter)
        for record in (r for r in structure if r["pool"]==name):
            form=tuple(map(tuple,json.loads(record["structure"])))
            alpha=F(record["alpha"])
            assert int(record["labelled_matchings"])==group[form]
            true=actual_by[form]
            for method,h in (("paired",true),("balanced",balanced)):
                size=F(sum(n for score,n in true.items() if tail(h,score)<=alpha),2**m)
                assert size==F(record[method+"_risk"])
                risk[alpha][method]+=size*group[form]/group.total()
        for record in (r for r in marg if r["pool"]==name):
            alpha=F(record["alpha"])
            for method in ("paired","balanced"):
                assert risk[alpha][method]==F(record["marginal_"+method+"_risk"])
            assert risk[alpha]["balanced"]==sum(n for s,n in balanced.items() if tail(balanced,s)<=alpha)/F(balanced.total())
        for record in (r for r in scores if r["pool"]==name):
            score=int(record["score"])
            joint=sum(cnt*actual_by[f][score] for f,cnt in group.items())
            assert joint==int(record["joint_count"])
            assert F(joint,group.total()*2**m)==F(balanced[score],balanced.total())==F(record["probability"])
        print(name,"labelled pairings",group.total(),"value structures",len(group),"marginal balanced risks",
              {str(a):str(risk[a]["balanced"]) for a in alphas})
    print("structure/threshold rows",len(structure),"marginals",len(marg),"marginal scores",len(scores))


def independent_width(counts,m):
    # Count all j-category supersets that could contain the selected m individuals.
    # Each draw visiting h categories is counted C(J-h,j-h) times, giving a triangular inversion.
    counts=[n for n in counts if n]
    types=list(Counter(counts).items())
    species=len(counts)
    sums=[0]*(species+1)
    for selected in itertools.product(*(range(n+1) for _,n in types)):
        individuals=sum(x*c for x,(c,n) in zip(selected,types))
        ways=math.prod(math.comb(n,x) for x,(c,n) in zip(selected,types))
        sums[sum(selected)] += ways*math.comb(individuals,m)
    histogram=[]
    for j,s in enumerate(sums):
        histogram.append(s-sum(q*math.comb(species-i,j-i) for i,q in enumerate(histogram)))
    assert min(histogram)>=0 and sum(histogram)==math.comb(sum(counts),m)
    return histogram


def chances(a,b,depth):
    ca,cb=independent_width(a,depth),independent_width(b,depth)
    masses=Counter()
    for x,n in enumerate(ca):
        for y,k in enumerate(cb):
            masses[(x>y)-(x<y)]+=n*k
    return [F(masses[k],masses.total()) for k in (-1,0,1)]


def p03(src):
    witness=list(csv.DictReader(io.StringIO(output(src,"compare","examples/near_tie.csv","--depth",51,"--fraction"))))[0]
    assert witness["sign_a_b"]=="1" and F(witness["exact_delta_fraction"])==F(1,math.comb(100,51))
    print("near-tie m=51",witness["delta_a_b"],"sign",witness["sign_a_b"],"fraction",witness["exact_delta_fraction"])
    ranks=table(src/"evidence/extension/rank-chances.csv")
    for row in ranks:
        vals=defaultdict(list)
        for r in table(src/"data"/(row["scenario"]+".csv")):
            vals[r["group"]].append(int(r["count"]))
        true=chances(*vals.values(),int(row["depth"]))
        assert true==[F(row["fraction_"+k]) for k in ("lt","eq","gt")]
        if (row["scenario"],row["depth"])==("r08","36"):
            print("r08 at m=36",*[round(float(v),9) for v in true])
    A=[6,6,1,1,1,1]; B=[8,2,2,2,2]
    for row in table(src/"evidence/extension/double-enumeration.csv"):
        d=int(row["depth"])
        probs=chances(A,B,d)
        assert probs==[F(row["p_"+k]) for k in ("lt","eq","gt")]
        ha,hb=independent_width(A,d),independent_width(B,d)
        delta=F(sum(i*n for i,n in enumerate(ha)),sum(ha))-F(sum(i*n for i,n in enumerate(hb)),sum(hb))
        assert delta==F(row["delta"])
    print("32/32 exact triples matched integer superset binomial inversion. Checked two-crossing means and three probabilities at all 17 depths.")


def trial_key(row):
    return int(row["k"]),row["design"],float(row["risk"]),int(row["repeat"])


def weights(data,k,start,end,adjust):
    def col(name):
        return np.array([int(r[name]) if r[name] else -1 for r in data])
    parts=[np.eye(2*k)[col("subject")-1],np.eye(k)[col("period")-1],np.eye(k)[col("current")]]
    if adjust:
        parts.append((col("previous")[:,None]==np.arange(k)).astype(float))
    X=np.column_stack(parts)
    C=np.zeros(X.shape[1]); C[3*k+start]=-1; C[3*k+end]=1
    w=np.linalg.pinv(X.T,rcond=1e-12)@C
    return w if np.max(abs(X.T@w-C))<1e-9 else None


def p04(src):
    grid=src/"evidence/sensitivity"
    schedule=defaultdict(list)
    for r in table(grid/"schedule-cells.csv"):
        schedule[int(r["k"]),r["design"]].append(r)
    carry=table(grid/"carry-grid.csv"); prefixes=table(grid/"prefix-contrasts.csv")
    max_err=0
    for r in carry:
        k=int(r["k"]); d=r["design"]; data=schedule[k,d]
        w=weights(data,k,int(r["first"]),int(r["last"]),False)
        delta=float(w @ np.array([x["previous"]==r["spike"] for x in data]))
        max_err=max(max_err,abs(delta-float(r["omitted_bias"])),abs(delta-float(r["formula_bias"])))
        if r["first"]==r["spike"]=="0" and int(r["last"])==k-1:
            print("first carry spike",k,d,"end-minus-start omitted bias",round(delta,4))
    for r in prefixes:
        k=int(r["k"]); d=r["design"]; period=int(r["periods"])
        data=[v for v in schedule[k,d] if int(v["period"])<=period]
        w=weights(data,k,int(r["first"]),int(r["last"]),True)
        assert (w is not None)==bool(int(r["adjusted_estimable"]))
        if w is not None:
            max_err=max(max_err,abs(np.linalg.norm(w)-float(r["noise_sd"])))
    assert max_err<1e-10
    trials=defaultdict(list)
    for r in table(src/"evidence/study/observations.csv.gz"):
        if r["observed"]=="1":
            trials[trial_key(r)].append(r)
    errors=defaultdict(dict)
    for (k,design,risk,rep),data in trials.items():
        for model in ("adjusted","omitted"):
            w=weights(data,k,0,k-1,model=="adjusted")
            for c in ("zero","spike"):
                if w is not None:
                    errors[k,risk,c,model,rep][design]=float(w @ np.array([float(r["y_"+c]) for r in data]))-1.5
    paired=table(src/"evidence/paired/paired-trials.csv")
    for r in paired:
        e=errors[int(r["k"]),float(r["risk"]),r["carry"],r["model"],int(r["repeat"])]
        cat=({0:"neither",2:"both"}.get(len(e)) or "only_"+next(iter(e)))
        assert r["state"]==cat
        if len(e)==2:
            assert abs(e["williams"]**2-e["cyclic"]**2-float(r["squared_error_difference"]))<2e-10
    for r in table(src/"evidence/paired/paired-summary.csv"):
        k,risk,c,model=int(r["k"]),float(r["risk"]),r["carry"],r["model"]
        vals=[errors[k,risk,c,model,rep] for rep in range(int(r["attempts"]))]
        same=[e for e in vals if len(e)==2]
        counts=[len(same),sum(set(e)=={"cyclic"} for e in vals),sum(set(e)=={"williams"} for e in vals),sum(not e for e in vals)]
        assert counts==[int(r[s]) for s in ("both","only_cyclic","only_williams","neither")]
        diffs=[e["williams"]**2-e["cyclic"]**2 for e in same]
        mean=statistics.mean(diffs); se=statistics.stdev(diffs)/math.sqrt(len(diffs))
        assert abs(mean-float(r["mean_squared_error_difference"]))<1e-11 and abs(se-float(r["paired_mcse"]))<1e-11
        if (risk,c,model)==(.2,"spike","adjusted"):
            print("common estimable",k,"counts",counts,"paired squared-error mean",mean,"MCSE",se)
    print("carry contrasts",len(carry),"adjusted prefix contrasts",len(prefixes),"max numeric delta",max_err,
          "raw-fit paired trials",len(paired),"summaries",16)


if __name__=="__main__":
    slot=sys.argv[1]
    name,expected=TREES[slot]
    root=REPO/(name+"--4870ed28--"+slot.lower())
    actual=tree_hash(root).hex()
    print("frozen",COMMIT,slot,"tree",actual,flush=True)
    assert actual==expected,(expected,actual)
    print("CPython",platform.python_version(),"NumPy",np.__version__,"SciPy",scipy.__version__)
    {"P01":p01,"P02":p02,"P03":p03,"P04":p04}[slot](root)
    print("PASS")

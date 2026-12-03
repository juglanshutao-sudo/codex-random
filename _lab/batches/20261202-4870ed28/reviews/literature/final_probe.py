"""Repeat the independent literature review at the V3 Git object and check published tables."""
import csv
import itertools
import json
import math
import statistics
from collections import Counter, defaultdict
from fractions import Fraction as F
import check

check.COMMIT = "3ed95dd6ff5fbd7c046d0afeb12586e3b54c3364"


def table(slot, path):
    return list(csv.DictReader(check.frozen(slot,path).decode().splitlines()))


def stop():
    repeated=check.p01()
    matches=table(1,"data/matched.csv")
    assert len(matches)==54
    for row in matches:
        p,r=F(row["p"]),int(row["r"])
        if row["design"]=="inverse":
            cost=r/p
        else:
            cost=sum(sum(math.comb(t,k)*p**k*(1-p)**(t-k) for k in range(min(r,t+1))) for t in range(int(row["cap"])))
        lo=math.floor(cost)
        hi=math.ceil(cost)
        weight=cost-lo
        assert (int(row["n_low"]),int(row["n_high"]))==(lo,hi)
        mse=p*(1-p)*((1-weight)/lo+weight/hi)
        for name,exact in [("target_cost",cost),("mean_trials",cost),("prob_high",weight),("mse_proportion",mse)]:
            assert math.isclose(float(row[name]),float(exact),rel_tol=1e-12,abs_tol=1e-14)
    return {"equal_cost_rows":len(matches),"exact_tail_path_cells":len(repeated["path_checks"]),"p_half_r3":repeated["r3_p_half_equal_cost"]}


def paired():
    old=check.p02()
    rows=table(2,"evidence/matching-marginals.csv")
    multilevel=next(r for r in rows if r["pool"]=="review_multilevel" and r["alpha"]=="1/10")
    assert int(multilevel["labelled_matchings"])==old["labelled_matchings"] and multilevel["marginal_balanced_risk"]==old["marginal_balanced_risk"]
    weights=Counter()
    for r in table(2,"evidence/matching-structures.csv"):
        if r["pool"]=="review_multilevel" and r["alpha"]=="1/10":
            weights[r["balanced_risk"]]+=int(r["labelled_matchings"])
    assert weights==old["conditional_balanced_risk_hist"]
    seven=next(r for r in rows if r["pool"]=="seven_binary" and r["alpha"]=="1/20")
    N=math.comb(14,7)
    two_tails=2*sum(math.comb(7,k)**2 for k in (0,1))
    assert F(two_tails,N)==F(seven["marginal_balanced_risk"])==F(25,858)
    return {"multilevel":old,"binary_actual_equal_pool_ratio":str(F(two_tails,N))}


def counts():
    old=check.p03()
    exact=table(3,"evidence/extension/two-crossings.csv")
    assert [F(r["exact_delta_fraction"]) for r in exact]==list(map(F,old["all_exact_differences"]))
    a,b=old["a"],old["b"]
    def hist(v,m):
        labels=[i for i,c in enumerate(v) for _ in range(c)]
        return Counter(len(set(subset)) for subset in itertools.combinations(labels,m))
    for row in table(3,"evidence/extension/double-enumeration.csv"):
        m=int(row["depth"])
        a_hist,b_hist=hist(a,m),hist(b,m)
        bins=Counter()
        for i,x in a_hist.items():
            for j,y in b_hist.items():
                bins[(i>j)-(i<j)]+=x*y
        total=sum(bins.values())
        assert all(F(bins[s],total)==F(row[key]) for s,key in [(-1,"p_lt"),(0,"p_eq"),(1,"p_gt")])
    odds=next(r for r in table(3,"evidence/extension/rank-chances.csv") if r["scenario"]=="r08" and r["depth"]=="36")
    assert all(float(F(odds[key]))==old["r08_d36_sign_probabilities"][str(s)] for s,key in [(-1,"fraction_lt"),(0,"fraction_eq"),(1,"fraction_gt")])
    near=table(3,"evidence/extension/v2_near_tie.csv")[0]
    assert F(near["exact_delta_fraction"])==F(1, math.comb(100,51))
    return {"double_crossing_depths":old["exact_intervals"],"all_depths_bivariate_rank_laws_checked":len(exact),"r8_m36":old["r08_d36_sign_probabilities"],"near_tie":near["exact_delta_fraction"]}


def period():
    old=check.p04()
    prefixes={(row["k"],row["design"],row["retained_periods"]):len(row["estimable_pairs"]) for row in old["data"]}
    check_prefixes=[]
    for row in table(4,"evidence/sensitivity/prefix-summary.csv"):
        k,d=int(row["k"]),int(row["periods"])
        key=k,row["design"],d
        if key in prefixes:
            assert prefixes[key]==int(row["adjusted_estimable"])
            check_prefixes.append([*key,prefixes[key]])
    cells=defaultdict(list)
    for r in table(4,"evidence/sensitivity/schedule-cells.csv"):
        cells[int(r["k"]),r["design"],int(r["current"])].append(r["previous"])
    errors=[]
    sensitivity=table(4,"evidence/sensitivity/carry-grid.csv")
    for r in sensitivity:
        groups=[cells[int(r["k"]),r["design"],int(r[treatment])] for treatment in ("first","last")]
        means=[F(g.count(r["spike"]),len(g)) for g in groups]
        b=means[1]-means[0]
        errors.append(abs(float(b)-float(r["omitted_bias"])))
        assert abs(float(b)-float(r["formula_bias"])) < 1e-13
    assert max(errors)<1e-10
    obs=defaultdict(dict)
    for r in table(4,"evidence/study/estimates.csv"):
        if r["risk"]=="0.2" and r["model"]=="adjusted" and r["carry"]=="spike":
            obs[int(r["k"]),int(r["repeat"])][r["design"]]=float(r["error"]) if int(r["estimable"]) else None
    summaries={}
    for row in table(4,"evidence/paired/paired-summary.csv"):
        if row["risk"]!="0.2" or row["model"]!="adjusted" or row["carry"]!="spike":
            continue
        k=int(row["k"])
        masks=Counter()
        delta=[]
        for i in range(128):
            x,y=obs[k,i]["cyclic"],obs[k,i]["williams"]
            masks[x is not None,y is not None]+=1
            if x is not None and y is not None:
                delta.append(y*y-x*x)
        assert [masks[m] for m in [(True,True),(True,False),(False,True),(False,False)]]==[int(row[z]) for z in ("both","only_cyclic","only_williams","neither")]
        loss,se=statistics.mean(delta),statistics.stdev(delta)/math.sqrt(len(delta))
        assert math.isclose(loss,float(row["mean_squared_error_difference"])) and math.isclose(se,float(row["paired_mcse"]))
        summaries[k]=[len(delta),loss,se]
    return {"svd_prefix_results":check_prefixes,"sensitivity_rows":len(sensitivity),"max_carry_bias_error":max(errors),"paired_risk_0_2":summaries}


print(json.dumps({"revision":check.COMMIT,"P01":stop(),"P02":paired(),"P03":counts(),"P04":period()},indent=2))

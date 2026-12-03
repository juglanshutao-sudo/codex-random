"""Paired outage and working-covariance sensitivity study for small wedge designs."""
import argparse
import csv
import gzip
import io
import itertools
import json
import math
from pathlib import Path

import numpy as np

from study import NORMAL, Z, write_csv
from wedge import Calendar, Frame, enumerate_designs, require, summary


def unlisted_outages(cal, units, span):
    n = len(cal.names)
    require(1 <= units <= n and 1 <= span <= cal.t, "span or outage count outside this calendar")
    count = math.comb(n,units)*(cal.t-span+1)**units
    require(count <= 10000, "this exact experiment permits up to 10000 generated masks")
    declared = {frozenset(m) for m in cal.masks.values()}
    result = {}
    for clusters in itertools.combinations(range(n), units):
        for starts in itertools.product(range(cal.t-span+1),repeat=units):
            missing = {(c,p) for c,k in zip(clusters,starts) for p in range(k,k+span)}
            if frozenset(missing) in declared:
                continue
            name = " ".join(f"{c+1}@{p+1}" for c,p in zip(clusters,starts))
            result[name] = missing
    require(result,"no unlisted mask matches the requested outages")
    return result


def first_tie(values, best):
    return next(k for k,v in values.items() if math.isclose(v,best,rel_tol=1e-10))


def outage_study(cal, dest, units, span):
    declared = enumerate_designs(cal)
    winner = summary(declared)["minimax"]
    seq = tuple(winner["switch"])
    masks = unlisted_outages(cal, units, span)
    all_mins = {s:min(info.values()) for s,info,_ in declared}
    new_info = {}
    masks_data = []
    with (dest/"outage-information.csv").open("w",newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["switch","outage","cells_remaining","people_remaining","information","estimable"])
        for name, lost in masks.items():
            frame = Frame(cal,lost)
            masks_data.append(dict(outage=name, removed=cal.labels(sorted(lost))))
            for s,_,_ in declared:
                ans,_ = frame.fit(s)
                value = ans["information"]
                writer.writerow([",".join(map(str,s)),name,ans["observed_cells"],frame.n_people,value,ans["estimable"]])
                all_mins[s] = min(all_mins[s],value)
                if s==seq:
                    new_info[name]=value
    (dest/"outage-masks.json").write_text(json.dumps(masks_data,ensure_ascii=False,indent=2)+"\n")
    y = min(new_info.values())
    worst = first_tie(new_info,y)
    opt = max(all_mins.values())
    ties = [s for s,i in all_mins.items() if math.isclose(i,opt,rel_tol=1e-10)]
    f = Frame(cal,masks[worst])
    baseline = winner["minimum_info"]
    retention = y/baseline if baseline else None
    report = dict(original_scenario_count=len(cal.masks), new_scenario_count=len(masks),
                  feasible_schedules=len(declared), frozen_switch=seq, original_worst_information=baseline,
                  unlisted_worst_information=y, retention_fraction=retention,
                  H3_meets_90_percent=retention >= .9 if retention is not None else None,
                  unlisted_worst_outage=worst, removed=cal.labels(sorted(masks[worst])),
                  unlisted_nonestimable=sum(i==0 for i in new_info.values()),
                  unlisted_minimum_witnesses=sum(math.isclose(i,y,rel_tol=1e-10) for i in new_info.values()),
                  combined_minimax_information=opt, combined_minimax_tied_schedules=ties,
                  frozen_combined_minimum=all_mins[seq], worst_remaining_people=f.n_people)
    return report, masks[worst]


def covariance_study(cal,cfg,switch,lost,dest):
    working = Frame(cal,lost)
    fitted,w = working.fit(switch)
    if w is None:
        return {"performed":False, "reason":"chosen outage aliases treatment under categorical time"}
    rng = np.random.default_rng(1203)
    z = rng.normal(size=(6000,len(w)))
    latent = rng.normal(size=z.shape)
    rows, series = [], []
    for rho,decay in itertools.product([.01,.08,.25],[.55,.8,1.]):
        truth = Frame(Calendar(dict(cfg,icc=rho,decay=decay)),lost)
        oracle,_ = truth.fit(switch)
        # Factor the true covariance, keeping the working GLS weights fixed.
        # Very large cell sizes can require the independent and correlated
        # contributions to be generated separately to preserve tiny contrasts.
        if truth.factor is not None:
            lw = truth.factor.T @ w
            actual_se = float(np.linalg.norm(lw))
            draws = z @ lw
        else:
            sizes = cal.sizes[truth.c,truth.p]
            individual = np.sqrt((1-rho)/sizes) * w
            coeff = np.zeros(len(w))
            for cluster in np.unique(truth.c):
                ids = np.flatnonzero(truth.c==cluster)
                if decay == 1:
                    coeff[ids[0]] = np.sqrt(rho)*sum(w[ids])
                else:
                    gap = abs(truth.p[ids,None]-truth.p[ids])
                    coeff[ids] = np.linalg.cholesky(rho*decay**gap).T@w[ids]
            actual_se = float(np.sqrt(individual@individual+coeff@coeff))
            draws = z@individual + latent@coeff
        reported_se = fitted["se"]
        coverage = 2*NORMAL.cdf(Z*reported_se/actual_se)-1
        observed = float(np.mean(np.abs(draws) <= Z*reported_se))
        efficiency = (oracle["se"]/actual_se)**2
        assert efficiency <= 1+1e-10
        if math.isclose(rho,cal.rho) and math.isclose(decay,cal.decay):
            assert abs(coverage-.95)<1e-10 and abs(efficiency-1)<1e-10
        rows.append(dict(true_icc=rho,true_decay=decay,working_icc=cal.rho,working_decay=cal.decay,
                         true_effect=.25, analytic_bias=0, reported_se=reported_se,
                         actual_se=actual_se,oracle_se=oracle["se"], relative_efficiency=efficiency,
                         exact_coverage=coverage,replicates=len(z), covered=int(np.sum(abs(draws)<=Z*reported_se)),
                         empirical_coverage=observed, coverage_mcse=math.sqrt(observed*(1-observed)/len(z)),
                         empirical_bias=np.mean(draws), empirical_se=np.std(draws,ddof=1)))
        series.append(draws)
    write_csv(dest/"covariance-grid.csv",rows)
    with (dest/"covariance-draws.csv.gz").open("wb") as f:
        with gzip.GzipFile(fileobj=f,filename="",mode="wb",mtime=0) as gz:
            with io.TextIOWrapper(gz,encoding="ascii",newline="") as txt:
                wr=csv.writer(txt)
                wr.writerow(["replicate"]+[f"error_rho{r['true_icc']}_decay{r['true_decay']}" for r in rows])
                for i,draw in enumerate(np.array(series).T,1):
                    wr.writerow([i,*[format(x,".12g") for x in draw]])
    worst=min(rows,key=lambda r:r["exact_coverage"])
    return {"performed":True,"worst_grid_cell":worst,"H4_all_above_90_percent":worst["exact_coverage"]>=.9}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("calendar",type=Path)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--units",type=int,default=2)
    p.add_argument("--span",type=int,default=2)
    args=p.parse_args()
    try:
        cfg=json.loads(args.calendar.read_text())
        cal=Calendar(cfg)
        args.out.mkdir(parents=True,exist_ok=True)
        report,lost=outage_study(cal,args.out,args.units,args.span)
        report["covariance_sensitivity"]=covariance_study(cal,cfg,report["frozen_switch"],lost,args.out)
        payload=json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)
        (args.out/"stress-summary.json").write_text(payload+"\n")
        print(payload)
    except (KeyError, ValueError,OSError) as exc:
        p.exit(2,f"calendar: {exc}\n")


if __name__=="__main__":
    main()

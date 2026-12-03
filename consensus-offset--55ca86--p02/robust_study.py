#!/usr/bin/env python3
"""Calibrate absolute scores on null rounds; evaluate on independent held-out rounds."""
import argparse
import json
from pathlib import Path
from statistics import NormalDist

import numpy as np

from study import mean_se, score_arrays, write_csv

SIZES = (5, 10, 20)
FAMILIES = ("normal", "laplace", "three_point")


def uniforms(raw):
    return (raw.astype(np.float64) + 0.5) / 2**32


def noise_for(raw, family):
    u = uniforms(raw)
    if family == "three_point":
        return np.select([u < 1/8, u >= 7/8], [-2., 2.], default=0.)
    if family == "laplace":
        return -np.sign(u-.5) * np.log1p(-2*abs(u-.5)) / np.sqrt(2)
    inv = NormalDist().inv_cdf
    return np.fromiter((inv(v) for v in u.flat), dtype=np.float64, count=u.size).reshape(u.shape)


def magnitudes(x):
    n = x.shape[1]
    scores = score_arrays(x)
    # Form the common numerator first. On the three-point grid it is exactly
    # representable, including half-unit shifts, so true ties stay tied.
    numerator = abs(n * x - x.sum(axis=1, keepdims=True))
    scores["mean_in"], scores["mean_out"] = numerator / n, numerator / (n-1)
    return {name:abs(value) for name,value in scores.items()}


def cutoff(values, alpha):
    flat = values.ravel()
    target = alpha * flat.size
    pivot = flat.size - int(np.ceil(target))
    q = np.partition(flat, pivot)[pivot]
    above, tied = np.count_nonzero(flat>q), np.count_nonzero(flat==q)
    gamma = float(np.clip((target-above)/tied,0,1))
    return q, gamma, above/flat.size, (above+tied)/flat.size


def flags(scores, rule, u):
    q, gamma, *_ = rule
    return (scores > q) | ((scores == q) & (u < gamma))


def experiment(raw, destination, alpha=.05):
    calibration, outcomes, comparisons, examples = [], [], [], []
    u_ties = uniforms(raw[2])
    for family in FAMILIES:
        train, heldout = (noise_for(draws, family) for draws in raw[:2])
        for n in SIZES:
            fit = {m:cutoff(s,alpha) for m,s in magnitudes(train[:,:n]).items()}
            for method, rule in fit.items():
                calibration.append([family,n,method,alpha,*rule])
            for k in sorted({0,1,n//2,n}):
                x = heldout[:,:n].copy()
                x[:,:k] += 2.5
                scores = magnitudes(x)
                signal = {m:flags(s,fit[m],u_ties[:,:n]) for m,s in scores.items()}
                for group, region, metric in (("shifted",slice(0,k),"miss"),("unshifted",slice(k,n),"false_alarm")):
                    if not x[:,region].size:
                        continue
                    by_method = {}
                    for m, val in signal.items():
                        events = (~val if group=="shifted" else val)[:,region]
                        by_method[m] = events.mean(axis=1)
                        outcomes.append([family,n,k,group,metric,m,*mean_se(by_method[m])])
                    for center in ("mean","median"):
                        before, after = center+"_in", center+"_out"
                        different = np.count_nonzero(signal[before][:,region] != signal[after][:,region])
                        comparisons.append([family,n,k,group,metric,center,x[:,region].size,different,
                                            *mean_se(by_method[after]-by_method[before])])
                if k == 1:
                    discord = np.argwhere(signal["median_in"] != signal["median_out"])
                    if len(discord):
                        i,j = map(int,discord[0])
                        examples.append(dict(family=family,n=n,k=k,round_index=i,lab_index=j,
                                             readings=x[i].tolist(),tie_uniform=u_ties[i,j],
                                             scores={m:float(scores[m][i,j]) for m in ("median_in","median_out")},
                                             flags={m:bool(signal[m][i,j]) for m in ("median_in","median_out")}))
    write_csv(destination/"cutoffs.csv",["family","n","method","target","cutoff","tie_probability",
                                         "training_rate_gt","training_rate_ge"],calibration)
    write_csv(destination/"holdout.csv",["family","n","k","group","metric","method","rate","mcse_conditional"],outcomes)
    write_csv(destination/"differences.csv",["family","n","k","group","metric","center","comparisons",
                                            "discordant","out_minus_in","mcse_paired_conditional"],comparisons)
    (destination/"witnesses.json").write_text(json.dumps(examples,indent=2)+"\n",encoding="utf-8")
    mean_ok = all(row[7]==0 for row in comparisons if row[5]=="mean")
    median_diff = any(row[7]>0 for row in comparisons if row[5]=="median" and row[0] in ("normal","laplace"))
    print(f"mean mismatches {sum(r[7] for r in comparisons if r[5]=='mean')}; "
          f"continuous median disagreements present {median_diff}; saved {len(examples)} witnesses")
    return mean_ok and median_diff


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--replay",type=Path,help="saved uint32 uniform draws (.npy)")
    p.add_argument("--rounds",type=int,default=15000,help="training and evaluation rounds each")
    p.add_argument("--seed",type=int,default=612035)
    args=p.parse_args()
    if not 2<=args.rounds<=75000 or args.seed<0:
        p.error("require 2 to 75000 rounds and a nonnegative seed")
    try:
        shape = (3,args.rounds,max(SIZES))
        if args.replay:
            raw=np.load(args.replay,allow_pickle=False)
            if raw.dtype!=np.uint32 or raw.shape!=shape:
                raise ValueError(f"expected uint32 draws of shape {shape}")
        else:
            streams=np.random.SeedSequence(args.seed).spawn(3)
            raw=np.stack([np.random.Generator(np.random.PCG64(s)).integers(
                0,2**32,size=shape[1:],dtype=np.uint32) for s in streams])
        args.out.mkdir(parents=True,exist_ok=True)
        if any(args.out.iterdir()):
            raise ValueError("output directory must be empty")
        if not args.replay:
            np.save(args.out/"uniforms.npy",raw,allow_pickle=False)
        metadata = dict(seed=None if args.replay else args.seed,rounds_per_split=args.rounds,sizes=SIZES,
                        families=FAMILIES,seed_streams=["training","evaluation","evaluation_tie_uniform"],
                        alpha=.05,delta=2.5,numpy=np.__version__)
        (args.out/"design.json").write_text(json.dumps(metadata,indent=2)+"\n",encoding="utf-8")
        ok=experiment(raw,args.out)
    except (ValueError,OSError,EOFError) as err:
        p.exit(2,f"study error: {err}\n")
    return 0 if ok else 1


if __name__=="__main__":
    raise SystemExit(main())

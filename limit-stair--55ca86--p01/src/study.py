"""Paired censored-quantile experiment. One latent data set per law/n/replicate."""
import argparse
import csv
import gzip
import io
import json
import math
from itertools import product
from pathlib import Path

import numpy as np
from scipy.optimize import brentq
from scipy.special import ndtr, ndtri

from rkm import staircase, greenwood_diagnostic

LAWS = ("lognormal", "mixture")
MODES = ("independent2", "independent3", "informative2")
METHODS = ("reverse_KM", "half_limit", "complete_oracle")


def truth(law, p, sigma):
    if law == "lognormal":
        return math.exp(sigma*ndtri(p))
    def difference(logx):
        return .35*ndtr((logx+.8)/.4) + .65*ndtr((logx-.45)/.65) - p
    return math.exp(brentq(difference, -50, 50))


def generate(seed, law, n, rep, sigma):
    rng = np.random.default_rng(np.random.SeedSequence([seed, LAWS.index(law), n, rep]))
    z = rng.standard_normal(n)
    group = rng.random(n) < .35
    x = np.exp(sigma*z if law == "lognormal" else np.where(group, -.8+.4*z, .45+.65*z))
    return x, rng.random(n)


def limits_for(mode, x, u, two, three, median):
    if mode == "informative2":
        return np.array(two)[(u < np.where(x < median, .9, .1)).astype(int)]
    levels = two if mode == "independent2" else three
    return np.array(levels)[(u*len(levels)).astype(int)]


def rate(x):
    p = float(np.mean(x))
    return p, math.sqrt(p*(1-p)/len(x))


def rawrow(fit, target):
    lo, hi = fit['ci95']
    covered = lo <= target and (hi is None or target <= hi)
    point = fit['point']
    return [point,lo,hi,fit['ci_type'],int(covered),None if point is None else point-target]


def sample_csv(path, x, levels):
    with path.open('w', newline='') as handle:
        writer = csv.writer(handle)
        writer.writerow(["id","batch","value","limit","status","latent"])
        for i, (true, limit) in enumerate(zip(x, levels), 1):
            writer.writerow([i, f"L{limit:g}", max(true,limit), limit, "detect" if true>=limit else "lt", true])


def summarize(raw, target, total):
    errors = [r[-1] for r in raw if r[-1] is not None]
    flags = [r[3] for r in raw]
    coverage, mcse = rate([r[4] for r in raw])
    points, point_se = rate([r[0] is not None for r in raw])
    two, two_se = rate([s=='two_sided' for s in flags])
    semi, semi_se = rate([s in ('lower_open','upper_open') for s in flags])
    both, both_se = rate([s=='both_open' for s in flags])
    return dict(reps=total, true_q=target, coverage=coverage, coverage_mcse=mcse,
                point_rate=points, point_mcse=point_se, two_sided=two, two_sided_mcse=two_se,
                semi_open=semi, semi_open_mcse=semi_se, both_open=both, both_open_mcse=both_se,
                bias_when_estimated=float(np.mean(errors)) if errors else None,
                bias_mcse=float(np.std(errors,ddof=1)/np.sqrt(len(errors))) if len(errors)>1 else None)


def write_table(path, rows):
    with path.open('w', newline='') as file:
        writer = csv.DictWriter(file, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def run(args):
    if not (args.reps>=2 and args.seed>=0 and 0<args.p<1 and
            np.isfinite(args.sigma) and args.sigma>0 and all(n>=1 for n in args.n)):
        raise ValueError("invalid reps, seed, sample size, p or sigma")
    for levels in (args.levels2, args.levels3):
        if not np.all(np.isfinite(levels)) or sorted(set(levels))!=list(levels) or min(levels)<=0:
            raise ValueError("limits must be finite, positive and strictly increasing")
    args.out.mkdir(exist_ok=True, parents=True)
    settings = {k:v for k,v in vars(args).items() if k!='out'}
    (args.out/'settings.json').write_text(json.dumps(settings,indent=2)+'\n')
    summaries, paired, primary = [], [], []
    missed = False
    with (args.out/'replicates.csv.gz').open('wb') as binary, gzip.GzipFile(
            fileobj=binary, mode='wb', compresslevel=6, filename='', mtime=0) as zipped, io.TextIOWrapper(
            zipped, encoding="utf-8", newline='') as raw:
        writer = csv.writer(raw)
        writer.writerow(['law','mode','n','rep','method','censored_n','point','lo','hi','ci_type','cover','error'])
        for law, n in product(LAWS, args.n):
            target = truth(law,args.p,args.sigma)
            median = truth(law,.5,args.sigma)
            results = {(mode,method): [] for mode,method in product(MODES,METHODS)}
            for rep in range(args.reps):
                x, u = generate(args.seed,law,n,rep,args.sigma)
                all_seen = np.ones(n,dtype=bool)
                oracle = rawrow(greenwood_diagnostic(staircase(x,all_seen),args.p),target)
                for mode in MODES:
                    limits = limits_for(mode,x,u,args.levels2,args.levels3,median)
                    detected = x>=limits
                    observed = np.maximum(x,limits)
                    rkm = rawrow(greenwood_diagnostic(staircase(observed,detected),args.p),target)
                    substituted = np.where(detected,x,limits/2)
                    half = rawrow(greenwood_diagnostic(staircase(substituted,all_seen),args.p),target)
                    for method, row in zip(METHODS,(rkm,half,oracle)):
                        results[mode,method].append(row)
                        writer.writerow([law,mode,n,rep,method,n-int(detected.sum()),*row])
                    if law=="lognormal" and mode=="independent2":
                        if rep==0 and n==args.n[0]:
                            sample_csv(args.out/'first_sample.csv',x,limits)
                        if not missed and not rkm[4]:
                            sample_csv(args.out/'first_miss.csv',x,limits)
                            (args.out/'first_miss.json').write_text(json.dumps(
                                dict(law=law,mode=mode,n=n,rep=rep,seed=args.seed,
                                     true_q=target,results=dict(zip(METHODS,(rkm,half,oracle)))),indent=2)+'\n')
                            missed = True
            for mode in MODES:
                cell = []
                for method in METHODS:
                    summary = summarize(results[mode,method],target,args.reps)
                    summaries.append(dict(law=law,mode=mode,n=n,method=method,**summary))
                    cell.append(summary)
                diffs = np.array([r[4] for r in results[mode,METHODS[0]]])-np.array([r[4] for r in results[mode,METHODS[1]]])
                paired.append(dict(law=law,mode=mode,n=n,coverage_difference=float(diffs.mean()),
                                   paired_mcse=float(diffs.std(ddof=1)/np.sqrt(args.reps))))
                if law=="lognormal" and mode=="independent2":
                    a,b = (s['coverage'] for s in cell[:2])
                    primary.append(dict(n=n,rkm=a,half=b,meets_floor=a>=.92,
                                        closer_to_nominal=abs(a-.95)<abs(b-.95)))
    write_table(args.out/'summary.csv', summaries)
    write_table(args.out/'paired.csv', paired)
    outcome = {"cells":primary,"joint_hypothesis_survives":all(
        c['meets_floor'] and c['closer_to_nominal'] for c in primary)}
    (args.out/'hypothesis.json').write_text(json.dumps(outcome,indent=2)+'\n')
    print(json.dumps(outcome))


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--seed',type=int,default=551201)
    parser.add_argument('--n',type=int,nargs='+',default=[30,100,300])
    parser.add_argument('--reps',type=int,default=2000)
    parser.add_argument('--p',type=float,default=.1)
    parser.add_argument('--sigma',type=float,default=.7)
    parser.add_argument('--levels2',type=float,nargs=2,default=[.25,1.10])
    parser.add_argument('--levels3',type=float,nargs=3,default=[.22,.70,1.35])
    try:
        run(parser.parse_args())
    except ValueError as exc:
        parser.exit(2,f"invalid experiment: {exc}\n")

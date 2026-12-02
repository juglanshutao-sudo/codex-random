"""Paired study runner. All frequency columns contain integer trial counts."""
import csv
import json
import math
import platform
from itertools import product
from pathlib import Path
import numpy as np
from inference import endpoints, rounded, Z95
from oracle import population

RATIOS = (.5, 1., 2., 4., 8., 20.)
SEEDS = (4101, 4102, 4103)
TRIALS = 65536


def scenarios():
    for r in RATIOS:
        for noise, bias, sd in (("nominal",0.,1.), ("bias",.5,1.), ("scale",0.,1.5)):
            yield noise, r, bias, sd, 0., 0.
        for h, phase in product((.25,.5,1.,2.,4.), (0.,.25,.5,.75)):
            yield "nominal", r, 0., 1., h, phase


def summarize(data, truth, method, h):
    lo, hi = endpoints(data, 1., 1., method, h)
    finite = np.isfinite(hi)
    absent = np.isnan(hi)
    hits = (lo <= 1/truth) & (1/truth <= hi)
    n = len(data)
    missing = int(absent.sum())
    width = (hi[finite]-lo[finite])*truth
    q50, q90 = np.quantile(width, [.5,.9]) if width.size else ("","")
    issued = n-missing
    count = int(hits.sum())
    return hits, dict(hit=count, finite=int(finite.sum()), unbounded=int(np.isinf(hi).sum()),
                      empty=missing if method!="delta" else 0, withheld=missing if method=="delta" else 0,
                      issued=issued, conditional_hit_rate=count/issued if issued else "",
                      finite_width_median=q50, finite_width_p90=q90)


def save_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def primary(joint):
    n = sum(row["n"] for row in joint)
    a,b,c,d = (sum(row[k] for row in joint) for k in ("both","inverse_only","delta_only","neither"))
    dif = (b-c)/n
    total = (2*a+b+c)/n
    se_diff = math.sqrt(max(0,(b+c)/n-dif*dif)/(n-1))
    se_sum = math.sqrt(max(0,(4*a+b+c)/n-total*total)/(n-1))
    inv, delta = (a+b)/n, (a+c)/n
    return dict(n=n, both=a, inverse_only=b, delta_only=c, neither=d, inverse=inv, delta=delta,
                absolute_error_gain=abs(delta-.95)-abs(inv-.95),
                paired_se_difference=se_diff, paired_se_sum=se_sum,
                gain_lower_95=min(dif-Z95*se_diff,1.90-total-Z95*se_sum))


def run_study(out, trials, seeds):
    out = Path(out)
    if trials < 2 or not seeds or len(set(seeds)) != len(seeds) or min(seeds) < 0:
        raise ValueError("need at least two trials and distinct nonnegative seeds")
    if out.exists() and any(out.iterdir()):
        raise ValueError("choose a new or empty output directory")
    rows, pairs, samples = [], [], []
    max_discrepancy = 0.
    flags = 0
    for seed in seeds:
        rng = np.random.Generator(np.random.PCG64(seed))
        errors = rng.standard_normal(trials)
        for noise,r,bias,sd,h,phase in scenarios():
            latent = r + bias + sd * errors
            data = rounded(latent,r,h,phase) if h else latent
            inverse_hits = None
            for method in (("inverse","delta","expanded") if h else ("inverse","delta")):
                hits, metrics = summarize(data,r,method,h)
                prediction = population(r,bias,sd,h,phase,method)
                cell = dict(seed=seed,noise=noise,r=r,bias=bias,sd=sd,h=h,phase=phase)
                rows.append(dict(**cell, method=method, n=trials, **metrics,
                                 **{"oracle_"+key: val for key,val in prediction.items()}))
                for key,p in prediction.items():
                    diff = abs(metrics[key]-trials*p)
                    se = math.sqrt(trials*p*max(0,1-p))
                    flags += int(diff > 6*se+2)
                    max_discrepancy = max(max_discrepancy, diff/trials)
                if method == "inverse":
                    inverse_hits = hits
                else:
                    pairs.append(dict(**cell, comparator=method,n=trials,
                                      both=int((inverse_hits & hits).sum()),
                                      inverse_only=int((inverse_hits & ~hits).sum()),
                                      comparator_only=int((~inverse_hits & hits).sum()),
                                      neither=int((~inverse_hits & ~hits).sum())))
                if seed == seeds[0] and r == 2 and noise == "nominal" and (not h or (h==4 and phase==.5)):
                    lower,upper = endpoints(data[:24],1.,1.,method,h)
                    for i,(lo,hi) in enumerate(zip(lower,upper)):
                        shape = ("withheld" if method=="delta" else "empty") if np.isnan(hi) else (
                            "unbounded" if np.isinf(hi) else "finite")
                        samples.append(dict(**cell, method=method,index=i,latent=latent[i],observed=data[i],
                                            lower="" if np.isnan(lo) else lo, upper="" if not np.isfinite(hi) else hi,
                                            shape=shape,hit=int(hits[i])))
    subset = [dict(**row, delta_only=row["comparator_only"]) for row in pairs if
              row["noise"]=="nominal" and row["r"]==2 and not row["h"] and row["comparator"]=="delta"]
    summary = dict(primary=primary(subset),rows=len(rows),paired_rows=len(pairs),
                   oracle_discrepancies_flagged=flags,max_frequency_error=max_discrepancy,
                   trials=trials,seeds=seeds,python=platform.python_version(),numpy=np.__version__)
    out.mkdir(parents=True,exist_ok=True)
    save_csv(out/"counts.csv",rows)
    save_csv(out/"paired.csv",pairs)
    save_csv(out/"samples.csv",samples)
    (out/"summary.json").write_text(json.dumps(summary,indent=2)+"\n",encoding="utf-8")
    return summary

"""Reproduce the preregistered paired experiment or change budgets for exploration."""
import argparse
import csv
from dataclasses import asdict, replace
import hashlib
import json
import math
from pathlib import Path
import platform
from tempfile import TemporaryDirectory
from time import perf_counter_ns

import numpy as np
import scipy
from asian import Contract, estimate, geometric_price, payoffs

DEFAULTS = dict(seed=120203, paths=2048, pilot=128, replicates=256,
                reference_batches=64, reference_paths=32768, bootstrap=5000)
BASE = Contract()
CONTRACTS = {
    'ATM': BASE, 'K90': replace(BASE,strike=90), 'K110': replace(BASE,strike=110),
    'vol10': replace(BASE,vol=.10), 'vol50': replace(BASE,vol=.50),
}


def rng_for(seed, *keys):
    return np.random.Generator(np.random.PCG64(np.random.SeedSequence([seed,*keys])))


def trial(c, args, index, rep):
    def normals():
        return rng_for(args.seed,1,index,rep).standard_normal((args.paths,c.fixings))

    def plain():
        start = perf_counter_ns()
        value = float(payoffs(c,normals(),geometric=False).mean())
        return value, (perf_counter_ns()-start)/1e6

    def adjusted():
        start = perf_counter_ns()
        a,g = payoffs(c,normals())
        center = geometric_price(c)
        value,beta,fallback = estimate(a,g,args.pilot,center)
        elapsed = (perf_counter_ns()-start)/1e6
        return value,beta,fallback,elapsed,float(g.mean()),float((a-g).min())

    # Replay identical paths; alternate execution order to distribute warm-cache effects.
    if rep % 2 == 0:
        naive,plain_ms = plain()
        control,beta,fallback,control_ms,gm,gap = adjusted()
    else:
        control,beta,fallback,control_ms,gm,gap = adjusted()
        naive,plain_ms = plain()
    return dict(replicate=rep,stream=f"{args.seed}/1/{index}/{rep}", paths=args.paths,
                pilot_paths=args.pilot,production_paths=args.paths-args.pilot,naive=naive,
                control=control,beta=beta,zero_pilot=int(fallback),mean_geometric=gm,
                min_payoff_gap=gap,naive_ms=plain_ms,control_ms=control_ms)


def reference_batch(c, n, rng):
    # Advance levels directly, accumulating observed prices after each GBM step.
    dt = c.years/c.fixings
    levels = np.full(n,c.spot,dtype=float)
    total = np.zeros(n)
    for _ in range(c.fixings):
        levels *= np.exp((c.rate-.5*c.vol**2)*dt + c.vol*math.sqrt(dt)*rng.standard_normal(n))
        total += levels
    return float(math.exp(-c.rate*c.years)*np.maximum(total/c.fixings-c.strike,0).mean())


def se(x):
    return float(np.std(x,ddof=1)/math.sqrt(len(x)))


def interval(x):
    return np.quantile(x,[.0125,.9875]).tolist() if len(x) else None


def bootstrap(a, c, ref, args, *stream_keys):
    paired_rng = rng_for(args.seed,3,0,*stream_keys)
    ref_rng = rng_for(args.seed,3,1,*stream_keys)
    ratios, diffs = [], []
    for start in range(0,args.bootstrap,128):
        count = min(128,args.bootstrap-start)
        i = paired_rng.integers(len(a),size=(count,len(a)))
        j = ref_rng.integers(len(ref),size=(count,len(ref)))
        den = a[i].var(axis=1,ddof=1)
        num = c[i].var(axis=1,ddof=1)
        valid = den > 0
        ratios.extend((num[valid]/den[valid]).tolist())
        diffs.extend((c[i].mean(axis=1)-ref[j].mean(axis=1)).tolist())
    undefined = args.bootstrap-len(ratios)
    return None if undefined else interval(ratios), interval(diffs), undefined


def decision(ratio, difference):
    if ratio is not None and ratio[0] > .25:
        return 'contradicted'
    if difference is not None and (difference[0] > .05 or difference[1] < -.05):
        return 'contradicted'
    if ratio is None or difference is None:
        return 'inconclusive'
    if ratio[1] < .25 and difference[0] > -.05 and difference[1] < .05:
        return 'supported'
    return 'inconclusive'


def legacy_inference(ratio, difference):
    return dict(sample_rule=decision(ratio,difference), decision='population_variance_refuted',
                population_mean='undefined', population_second_moment='infinite',
                interval_scope='Empirical resampling of observed rows only; continuous-model OLS tails have no finite moments.')


def summarize(rows, c):
    def col(key):
        return np.asarray([row[key] for row in rows])
    naive, control, geom = col('naive'), col('control'), col('mean_geometric')
    vn, vc = float(naive.var(ddof=1)), float(control.var(ddof=1))
    center = geometric_price(c)
    return dict(contract=asdict(c), naive_mean=float(naive.mean()),control_mean=float(control.mean()),
                naive_mcse=se(naive),control_mcse=se(control),naive_variance=vn,control_variance=vc,
                variance_ratio=vc/vn if vn else None,exact_geometric=center,
                sample_geometric=float(geom.mean()),geometric_mcse=se(geom),
                geometric_z=(float(geom.mean())-center)/se(geom) if se(geom)>0 else None,
                beta_mean=float(col('beta').mean()),zero_pilot=int(col('zero_pilot').sum()),
                min_payoff_gap=float(col('min_payoff_gap').min()),
                naive_median_ms=float(np.median(col('naive_ms'))),
                control_median_ms=float(np.median(col('control_ms'))))


def write_rows(file, rows):
    with file.open('w',newline='',encoding='utf-8') as f:
        writer = csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def diagnostic(out, rows, result):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,(ax,left) = plt.subplots(1,2,figsize=(9.5,3.8),layout='constrained')
    ref = result['reference']['mean']
    ax.hist([r['naive']-ref for r in rows],bins=25,color='#657795',alpha=.8,label='Plain')
    ax.hist([r['control']-ref for r in rows],bins=18,color='#00785e',alpha=.85,label='Control')
    ax.set(xlabel='Estimate minus independent reference (price units)',ylabel='Replicates',
           title='At-the-money sampling error')
    ax.legend(frameon=False)
    scenarios = result['scenarios']
    labels = list(scenarios)
    ratios = [scenarios[k]['variance_ratio'] for k in labels]
    vals = [v if v is not None and v>0 else np.nan for v in ratios]
    left.scatter(vals,labels,color='#00785e',s=50)
    if any(np.isfinite(vals)):
        left.set_xscale('log')
    left.axvline(.25,color='#b75e35',linestyle='--',label='Primary threshold 0.25')
    left.set(xlabel='Control variance / plain variance',title='Equal path budgets')
    left.invert_yaxis()
    left.grid(axis='x',alpha=.2)
    left.legend(frameon=False,loc='lower right',fontsize=8)
    fig.savefig(out/'diagnostic.png',dpi=160)
    plt.close(fig)


def run(out, args):
    rows, scenarios = [], {}
    for index,(label,c) in enumerate(CONTRACTS.items()):
        block = [dict(scenario=label,**trial(c,args,index,i)) for i in range(args.replicates)]
        rows.extend(block)
        scenarios[label] = summarize(block,c)
    primary = rows[:args.replicates]
    ref_rows = [dict(batch=i,stream=f"{args.seed}/2/{i}",paths=args.reference_paths,
                     arithmetic_mean=reference_batch(BASE,args.reference_paths,rng_for(args.seed,2,i)))
                for i in range(args.reference_batches)]
    reference = np.array([r['arithmetic_mean'] for r in ref_rows])
    a = np.array([r['naive'] for r in primary])
    c = np.array([r['control'] for r in primary])
    ratio, diff, invalid = bootstrap(a,c,reference,args)
    params = {k:getattr(args,k) for k in DEFAULTS}
    registered = params == DEFAULTS
    source_hashes = {name:hashlib.sha256(Path(__file__).with_name(name).read_bytes()).hexdigest()
                     for name in ('asian.py','study.py','preregistration.json')}
    result = dict(analysis='preregistered' if registered else 'exploratory',parameters=params,
                  environment=dict(python=platform.python_version(),numpy=np.__version__,scipy=scipy.__version__),
                  sha256=source_hashes,scenarios=scenarios,
                  reference=dict(mean=float(reference.mean()),mcse=se(reference),
                                 total_paths=args.reference_batches*args.reference_paths),
                  primary=dict(variance_ratio=scenarios['ATM']['variance_ratio'],ratio_ci975=ratio,
                               mean_price_difference=float(c.mean()-reference.mean()),
                               price_difference_ci975=diff, bootstrap_undefined_ratios=invalid,
                               **legacy_inference(ratio,diff)))
    write_rows(out/'trials.csv',rows)
    write_rows(out/'reference.csv',ref_rows)
    (out/'summary.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    diagnostic(out,primary,result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,required=True,help='New output directory')
    for key,value in DEFAULTS.items():
        parser.add_argument('--'+key.replace('_','-'),type=int,default=value,
                            help=f"Default {value}")
    args = parser.parse_args()
    if args.seed < 0 or not 2 <= args.pilot < args.paths:
        parser.error('require seed >= 0 and 2 <= pilot < paths')
    if min(args.replicates,args.reference_batches) < 2 or args.reference_paths < 1 or args.bootstrap < 2:
        parser.error('require >=2 replicates, reference batches and bootstrap samples, >=1 reference path')
    out = args.out
    if out.exists():
        parser.error('output path already exists; choose a new directory')
    out.parent.mkdir(exist_ok=True,parents=True)
    with TemporaryDirectory(dir=out.parent) as tmp:
        stage = Path(tmp)/'study'
        stage.mkdir()
        result = run(stage,args)
        stage.rename(out)
    print(json.dumps(result['primary'],indent=2))


if __name__ == '__main__':
    main()

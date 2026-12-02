"""Post-review comparison of finite-variance Asian option control estimators."""
import argparse
from collections import Counter
from dataclasses import asdict, replace
import hashlib
import json
from pathlib import Path
import platform
from tempfile import TemporaryDirectory
from time import perf_counter_ns
from types import SimpleNamespace

import numpy as np
import scipy

from asian import bounded_estimate, estimate, geometric_price, payoffs
from study import BASE, CONTRACTS, bootstrap, reference_batch, rng_for, se, write_rows

HERE = Path(__file__).resolve().parent


def reachable_stress():
    rows = []
    for delta in (1e-3,1e-5,1e-7,1e-9):
        special = (BASE.strike+delta)*np.exp(np.tile([.1,-.1],6))
        prices = np.vstack([np.full((127,12),90.),special,np.full((1920,12),120.)])
        logs = np.log(prices)
        dt = BASE.years/BASE.fixings
        normals = (np.diff(logs,axis=1,prepend=np.full((len(prices),1),np.log(BASE.spot))) -
                   (BASE.rate-BASE.vol**2/2)*dt) / (BASE.vol*np.sqrt(dt))
        a,g = payoffs(BASE,normals)
        raw,beta,zero = estimate(a,g,128,geometric_price(BASE))
        bounded,bounded_beta,event = bounded_estimate(a,g,128,geometric_price(BASE))
        rows.append(dict(epsilon=delta,special_A=a[127],special_G=g[127],unbounded_beta=beta,
                         unbounded_estimate=raw,original_zero=zero,bounded_beta=bounded_beta,
                         bounded_estimate=bounded,bounded_event=event))
    return rows


def trial(c, cfg, index, rep, pilot):
    row = dict(replicate=rep,stream=f'{cfg.seed}/4/{index}/{rep}',plain_paths=cfg.paths,
               bounded_pilot=pilot,bounded_production=cfg.paths-pilot,fixed_production=cfg.paths,
               normal_draws_per_method=cfg.paths*c.fixings)
    methods = ('plain','bounded','fixed')
    # Each independent pricing call pays for its own normal generation and transforms.
    for shift in range(3):
        method = methods[(rep+shift)%3]
        start = perf_counter_ns()
        z = rng_for(cfg.seed,4,index,rep).standard_normal((cfg.paths,c.fixings))
        if method == 'plain':
            value = float(payoffs(c,z,geometric=False).mean())
        else:
            a,g = payoffs(c,z)
            center = geometric_price(c)
            if method == 'bounded':
                value,beta,event = bounded_estimate(a,g,pilot,center)
                row.update(bounded_beta=beta,bounded_event=event)
            else:
                value = float((a-(g-center)).mean())
        row[method+'_ms'] = (perf_counter_ns()-start)/1e6
        row[method] = value
    return row


def compare(rows, ref, cfg, index, method_id):
    method = ('bounded','fixed')[method_id]
    values = np.array([r[method] for r in rows])
    plain = np.array([r['plain'] for r in rows])
    vn = plain.var(ddof=1)
    ratio, diff, undefined = bootstrap(plain,values,ref,cfg,index,method_id)
    return dict(mean=float(values.mean()),mcse=se(values),
                variance_ratio=float(values.var(ddof=1)/vn) if vn>0 else None,
                ratio_ci975=ratio,undefined_ratio_resamples=undefined,
                mean_difference=float(values.mean()-ref.mean()),difference_ci975=diff,
                median_ms=float(np.median([r[method+'_ms'] for r in rows])))


def plot(out, summaries):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,ax = plt.subplots(figsize=(8,4.5),layout='constrained')
    labels = list(summaries)
    for index,(method,color) in enumerate([('bounded','#12755c'),('fixed','#a65324')]):
        points = [summaries[k][method]['variance_ratio'] for k in labels]
        x = [v if v is not None and v>0 else np.nan for v in points]
        y = np.arange(len(labels)) + (index-.5)*.25
        ax.scatter(x,y,label=method.capitalize()+' coefficient',color=color)
        for i,key in enumerate(labels):
            ci = summaries[key][method]['ratio_ci975']
            if ci and ci[0]>0:
                ax.hlines(y[i],ci[0],ci[1],color=color,alpha=.7)
    ax.set(yticks=np.arange(len(labels)),yticklabels=labels,xscale='log',
           xlabel='Sample variance / plain variance (paired 97.5% bootstrap intervals)',
           title='Independent-pilot clipping and fixed coefficient under equal path budgets')
    ax.invert_yaxis()
    ax.axvline(1,color='#444444',ls='--',lw=1)
    ax.legend(loc='upper right')
    ax.grid(axis='x',alpha=.22)
    fig.savefig(out/'diagnostic.png',dpi=160)
    plt.close(fig)


def run(out, quick=False):
    design = json.loads((HERE/'followup-design.json').read_text())
    cfg = SimpleNamespace(paths=design['paths_per_estimator'], **{k:design[k] for k in
                          ('seed','pilot','replicates','bootstrap','reference_paths','reference_batches')})
    if quick:
        cfg = SimpleNamespace(seed=781904,paths=128,pilot=8,replicates=12,
                              bootstrap=100,reference_paths=192,reference_batches=8)
    cases = {**CONTRACTS,'K145':replace(BASE,strike=145),'K170':replace(BASE,strike=170),
             'ATM expensive pilot':BASE}
    rows, refs, summaries = [], [], {}
    for index,(name,c) in enumerate(cases.items()):
        pilot = cfg.paths-1 if name=='ATM expensive pilot' else cfg.pilot
        block = [dict(scenario=name,**trial(c,cfg,index,rep,pilot)) for rep in range(cfg.replicates)]
        batches = []
        for batch in range(cfg.reference_batches):
            start = perf_counter_ns()
            val = reference_batch(c,cfg.reference_paths,rng_for(cfg.seed,5,index,batch))
            elapsed = (perf_counter_ns()-start)/1e6
            batches.append(dict(scenario=name,batch=batch,stream=f'{cfg.seed}/5/{index}/{batch}',
                                paths=cfg.reference_paths,arithmetic_mean=val,ms=elapsed))
        ref = np.array([r['arithmetic_mean'] for r in batches])
        plain = np.array([r['plain'] for r in block])
        events = Counter(r['bounded_event'] for r in block)
        betas = [r['bounded_beta'] for r in block]
        summaries[name] = dict(contract=asdict(c),pilot=pilot, reference_mean=float(ref.mean()),
                               reference_mcse=se(ref),reference_paths=len(ref)*cfg.reference_paths,
                               reference_ms=sum(r['ms'] for r in batches),plain_mean=float(plain.mean()),
                               plain_mcse=se(plain),plain_ms=float(np.median([r['plain_ms'] for r in block])),
                               beta_range=[min(betas),max(betas)],
                               bounded_events={k:events[k] for k in ('lower','upper','zero_variance','interior')},
                               bounded=compare(block,ref,cfg,index,0),fixed=compare(block,ref,cfg,index,1))
        rows.extend(block)
        refs.extend(batches)
    stress = reachable_stress()
    write_rows(out/'trials.csv',rows)
    write_rows(out/'reference.csv',refs)
    write_rows(out/'reachable-stress.csv',stress)
    result = dict(analysis='exploratory_smoke' if quick else 'post_review_exploratory',
                  estimands=dict(bounded='Arithmetic price, independent fitted beta projected to [0,2]',
                                 fixed='Arithmetic price, beta=1, all paths in production'),
                  population='Both estimators are absolutely integrable and have finite second moments under this GBM model.',
                  parameters=vars(cfg),scenarios=summaries,
                  intervals='Descriptive pointwise 97.5% intervals; omit ratio interval on any undefined resample.',
                  sha256={n:hashlib.sha256((HERE/n).read_bytes()).hexdigest() for n in
                          ('followup-design.json','bounded_study.py','asian.py','study.py')},
                  environment=dict(python=platform.python_version(),numpy=np.__version__,scipy=scipy.__version__))
    (out/'summary.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    plot(out,summaries)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,required=True,help='New output directory')
    parser.add_argument('--quick',action='store_true',help='Small smoke test on separate seeds')
    args = parser.parse_args()
    if args.out.exists():
        parser.error('output exists; choose a new directory')
    args.out.parent.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=args.out.parent) as tmp:
        stage = Path(tmp)/'followup'
        stage.mkdir()
        result = run(stage,args.quick)
        stage.rename(args.out)
    print(json.dumps(dict(analysis=result['analysis'],ATM=result['scenarios']['ATM']),indent=2))


if __name__ == '__main__':
    main()

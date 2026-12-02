import csv
import gzip
import itertools
import json
from pathlib import Path

import numpy as np
from .core import METHODS
from .experiment import scenario, run_case
from .reference import reference


def write_json(path, obj):
    path.write_text(json.dumps(obj,indent=2,allow_nan=False)+'\n')


def plot(rows, statuses, path):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, axs = plt.subplots(2,2,figsize=(10,6),sharex=True,sharey='row',layout='constrained')
    for col,coordinates in enumerate(('raw','normalized')):
        for index, method in enumerate(METHODS):
            key = coordinates,method
            trace = rows[key]
            for row,metric in enumerate(('state','cov')):
                ax = axs[row,col]
                ax.semilogy([v['step'] for v in trace],[max(v[metric],1e-18) for v in trace],
                            ['-','--',':'][index],color=['#176b70','#ab4a20','#51477f'][index],
                            label=method,linewidth=2)
                failure = statuses[key]['failure']
                if failure and row==0:
                    ax.text(.99,.035+.075*(2-index),f"{method} stopped at {failure['step']}",
                            ha='right',va='bottom',transform=ax.transAxes,fontsize=8)
                ax.grid(alpha=.17)
                if col==0: ax.set_ylabel("Relative state error" if metric=="state" else "Relative covariance error")
                if row==1: ax.set_xlabel('Observation step')
        axs[0,col].set_title(coordinates.capitalize()+' coordinates',loc='left')
    fig.legend(*axs[1,1].get_legend_handles_labels(), loc='outside lower center', ncols=3, frameon=False)
    fig.suptitle('Posterior error across 32 observations\nFloat32  ·  scale exponent 4  ·  separation 0.001  ·  noise 0.001  ·  seed 17',
                 fontsize=13)
    fig.savefig(path,dpi=130)
    plt.close(fig)


def decision(summaries,coordinates,metric,limit):
    grouped = {}
    for v in summaries:
        if (v['coordinates']==coordinates and v['dtype']=='float32' and v['e']>0 and
                v['d']==.001 and v['method'] in ('qr','joseph')):
            grouped.setdefault((v['e'],v['r'],v['seed']),{})[v['method']]=v
    ratios = []
    for pair in grouped.values():
        q,j = pair['qr'],pair['joseph']
        if not q['failure'] and not j['failure'] and q[metric]>0:
            ratios.append(j[metric]/q[metric])
    median = float(np.median(ratios)) if ratios else None
    verdict = 'inconclusive'
    if len(ratios)==len(grouped):
        yes = median>=limit if metric=='cov' else median<=limit
        verdict = 'supported on grid' if yes else 'rejected on grid'
    return dict(verdict=verdict,completed_pairs=len(ratios),planned_pairs=len(grouped),
                descriptive_ratio=median)


def study(out):
    out.mkdir(parents=True,exist_ok=True)
    fields = 'e d r seed dtype coordinates method step state cov gain latent_distance min_eig'.split()
    traces,statuses,summaries = {},{},[]
    with (out/'steps.csv.gz').open('wb') as stream, gzip.GzipFile(fileobj=stream,mode='wb',mtime=0) as compressed:
        from io import TextIOWrapper
        with TextIOWrapper(compressed,encoding='utf8',newline='') as handle:
            writer = csv.DictWriter(handle,fieldnames=fields,extrasaction='ignore')
            writer.writeheader()
            for d,r,seed in itertools.product((1,.001),(.1,.001),(17,29)):
                model,z,truth = scenario(d,r,seed,32)
                ref = reference(model,z)
                for e,dtype,coord,method in itertools.product((0,4,8),('float32','float64'),
                                                              ('raw','normalized'),METHODS):
                    scale = [10.**e,1,10.**-e] if coord=='raw' else [1]*3
                    rows,status = run_case(model,z,ref,method,dtype,scale,truth)
                    tag = dict(e=e,d=d,r=r,seed=seed,dtype=dtype,coordinates=coord,method=method)
                    writer.writerows({**tag,**row} for row in rows)
                    medians = {k: float(np.median([v[k] for v in rows])) if rows else None
                               for k in ('state','cov','gain')}
                    summaries.append({**tag,**status,**medians})
                    if (e,d,r,seed,dtype)==(4,.001,.001,17,'float32'):
                        traces[coord,method],statuses[coord,method] = rows,status
    write_json(out/'cases.json',summaries)
    result = dict(cases=len(summaries),accepted=sum(v['accepted'] for v in summaries),
                  failures=sum(v['failure'] is not None for v in summaries),
                  H1=decision(summaries,'raw','cov',10),H2=decision(summaries,'normalized','state',2))
    write_json(out/'verdicts.json',result)
    plot(traces,statuses,out/'errors.png')
    return result

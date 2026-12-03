"""Coverage, reportability and width on paired latent samples, including empty arms."""
import argparse
import csv
import gzip
import io
import json
from itertools import product
from pathlib import Path

import numpy as np

from rank_interval import rank_interval
from rkm import greenwood_diagnostic, staircase
from study import LAWS, MODES, generate, limits_for, sample_csv, truth, write_table
from subgroup import low_limit_arm

METHODS=('v1_greenwood','all_rank','low_arm_rank','complete_rank_oracle')


def endpoints(x,limits,p,threshold):
    seen=x>=limits
    observed=np.maximum(x,limits)
    step=staircase(observed,seen)
    v1=greenwood_diagnostic(step,p)
    legacy=dict(ci95=v1['ci95'],upper_closed=True)
    full=rank_interval(step,p,0.)
    arm=low_limit_arm(observed,seen,limits,threshold,p,0.)
    oracle=rank_interval(staircase(x,np.ones(x.size,bool)),p,0.)
    return int(arm['n']), (legacy,full,arm['interval'],oracle)


def measurement(interval,q):
    if interval is None:
        return dict(issued=0,informative=0,cover=0,zero_width=0,
                    lo=None,hi=None,hi_closed=None,width=None,both_interior=0)
    lo,hi=interval['ci95']
    informative=int(lo>0 or hi is not None)
    covers=(lo<=q and (hi is None or q<hi or (q==hi and interval['upper_closed'])))
    return dict(issued=1,informative=informative,cover=int(covers),
                zero_width=int(lo==hi),lo=lo,hi=hi,hi_closed=int(interval['upper_closed']),
                width=None if hi is None else hi-lo,both_interior=int(lo>0 and hi is not None))


def summarize(rows):
    total=len(rows)
    issued=sum(r['issued'] for r in rows)
    informative=sum(r['informative'] for r in rows)
    covered=sum(r['cover'] for r in rows)
    useful=sum(r['informative']*r['cover'] for r in rows)
    widths=np.array([r['width'] for r in rows if r['width'] is not None])
    joint=covered/total
    return dict(reps=total,issued=issued,refusals=total-issued,whole_support=issued-informative,
                joint_issue_cover=joint,joint_mcse=float(np.sqrt(joint*(1-joint)/total)),
                cover_given_issued=covered/issued if issued else None,
                informative_issue_cover=useful/total,finite_width_n=len(widths),
                both_interior_rate=sum(r['both_interior'] for r in rows)/total,
                zero_width_n=sum(r['zero_width'] for r in rows),
                finite_width_mean=float(widths.mean()) if len(widths) else None,
                finite_width_median=float(np.median(widths)) if len(widths) else None)


def run(config,out,reps):
    if reps<2:
        raise ValueError("at least two replicates are required")
    out.mkdir(exist_ok=True,parents=True)
    settings=json.loads(config.read_text())
    (out/'design.json').write_text(json.dumps(dict(base=settings,reps=reps,rare_seed=71204,
                                             rare_p=.1,rare_n=100),indent=2)+'\n')
    p=settings['p']
    summary,paired,primary=[],[],[]
    cells=list(product(LAWS,MODES,settings['n']))+[('uniform','rare01',100)]
    with (out/'width_replicates.csv.gz').open('wb') as binary, gzip.GzipFile(
         filename='',mode='wb',fileobj=binary,mtime=0,compresslevel=6) as gz, io.TextIOWrapper(gz,newline='') as raw:
        writer=csv.writer(raw)
        writer.writerow(['law','mode','n','rep','method','n_arm','true_q',*measurement(None,0).keys()])
        for law,mode,n in cells:
            methods={method:[] for method in METHODS}
            rare=law=='uniform'
            q=.1 if rare else truth(law,p,settings['sigma'])
            median=None if rare else truth(law,.5,settings['sigma'])
            rng=np.random.default_rng(71204)
            for rep in range(reps):
                if rare:
                    x=rng.random(n)
                    limits=np.where(rng.random(n)<.01,0.,2.)
                    threshold=0.
                else:
                    x,u=generate(settings['seed'],law,n,rep,settings['sigma'])
                    limits=limits_for(mode,x,u,settings['levels2'],settings['levels3'],median)
                    threshold=settings['levels3' if mode=='independent3' else 'levels2'][0]
                group_n,intervals=endpoints(x,limits,.1 if rare else p,threshold)
                for method,interval in zip(METHODS,intervals):
                    record=measurement(interval,q)
                    methods[method].append(record)
                    writer.writerow([law,mode,n,rep,method,group_n,q,*record.values()])
                if (law,mode,n,rep)==('lognormal','independent2',100,0):
                    sample_csv(out/'paired_sample.csv',x,limits)
            base=dict(law=law,mode=mode,n=n,true_q=q)
            stats={m:summarize(rows) for m,rows in methods.items()}
            summary.extend(dict(**base,method=m,**s) for m,s in stats.items())
            matched=list(zip(methods['all_rank'],methods['low_arm_rank']))
            width_diffs=[b['width']-a['width'] for a,b in matched if a['width'] is not None and b['width'] is not None]
            joint_diffs=np.array([b['cover']-a['cover'] for a,b in matched])
            paired.append(dict(**base,compared='low_arm_minus_all_rank',finite_pairs=len(width_diffs),
                width_mean_difference=float(np.mean(width_diffs)) if width_diffs else None,
                width_paired_mcse=float(np.std(width_diffs,ddof=1)/np.sqrt(len(width_diffs))) if len(width_diffs)>1 else None,
                joint_cover_difference=float(joint_diffs.mean()),
                joint_cover_paired_mcse=float(joint_diffs.std(ddof=1)/np.sqrt(reps))))
            if law=='lognormal' and mode=='independent2' and n in (100,300):
                primary.append(dict(n=n,mean_paired_width_change=paired[-1]['width_mean_difference'],
                                    joint_issue_cover=stats['low_arm_rank']['joint_issue_cover']))
    write_table(out/'width_summary.csv',summary)
    write_table(out/'width_paired.csv',paired)
    outcome=dict(cells=primary,criteria_on_ran_cells=all(
        r['mean_paired_width_change'] is not None and r['mean_paired_width_change']<0 and
        r['joint_issue_cover']>=.92 for r in primary) if primary else None)
    (out/'outcome.json').write_text(json.dumps(outcome,indent=2)+'\n')
    print(json.dumps(outcome))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('settings',type=Path)
    parser.add_argument('--out',required=True,type=Path)
    parser.add_argument('--reps',default=2000,type=int)
    args=parser.parse_args()
    run(args.settings,args.out,args.reps)

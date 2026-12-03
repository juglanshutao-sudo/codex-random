"""Replay artificial gaps and measure both estimators against reserved ground truth."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np

from rigid import Rig, read_trial

BASE = Path(__file__).resolve().parent


def stats(values):
    values = np.array(values,dtype=float)
    if not len(values):
        return {'frames':0,'rmse_mm':None,'p95_mm':None}
    return {'frames':len(values),'rmse_mm':float(np.sqrt(np.mean(values**2))),
            'p95_mm':float(np.percentile(values,95))}


def write_csv(path,rows):
    with path.open('w',newline='') as f:
        writer = csv.DictWriter(f,fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def score_trial(file):
    trial = read_trial(BASE/'samples'/file)
    windows,frames = [],[]
    for col,label in enumerate(trial.labels):
        donors = [i for i in range(len(trial.labels)) if i != col]
        for lo in (70,140,210,280):
            for size in (5,15,30):
                hi = lo+size
                if hi >= len(trial.xyz):
                    continue
                xyz = trial.xyz.copy()
                xyz[lo:hi,col] = np.nan
                gap, = Rig(xyz,col,donors,(0,45)).review(8.)
                details = dict(trial=file,target=label,start=lo+trial.first,length=size,accepted=int(not gap['reasons']))
                these = []
                for i,pred,_,_ in gap['frames']:
                    truth = trial.xyz[i,col]
                    alpha = (i-lo+1)/(size+1)
                    linear = xyz[lo-1,col]*(1-alpha)+xyz[hi,col]*alpha
                    assert pred is not None, 'Dataset must have complete non-collinear donors for paired replay'
                    these.append(dict(details,frame=i+trial.first,rigid_mm=float(np.linalg.norm(pred-truth)),
                                      linear_mm=float(np.linalg.norm(linear-truth))))
                frames.extend(these)
                rigid = stats([r['rigid_mm'] for r in these])
                linear = stats([r['linear_mm'] for r in these])
                winner = 'rigid' if rigid['rmse_mm'] < linear['rmse_mm'] else 'linear'
                if rigid['rmse_mm']==linear['rmse_mm']:
                    winner = 'tie'
                sides=gap['sides']
                windows.append(dict(details,left_n=sides['left']['n'],left_p95=sides['left']['p95_mm'],
                                    right_n=sides['right']['n'],right_p95=sides['right']['p95_mm'],
                                    reasons='|'.join(gap['reasons']),rigid_rmse=rigid['rmse_mm'],rigid_p95=rigid['p95_mm'],
                                    linear_rmse=linear['rmse_mm'],linear_p95=linear['p95_mm'],lower_rmse=winner))
    return windows,frames


def main(out):
    out.mkdir(exist_ok=False,parents=True)
    windows,frames = [],[]
    summaries = []
    for file in ('pelvis.c3d','pelvis02.c3d'):
        w,f = score_trial(file)
        windows.extend(w)
        frames.extend(f)
        for size in (5,15,30):
            pop = [r for r in w if r['length']==size]
            for subset in ('all','accepted'):
                ws = [r for r in pop if subset=='all' or r['accepted']]
                fs = [r for r in f if r['length']==size and (subset=='all' or r['accepted'])]
                summaries.append(dict(trial=file,length=size,subset=subset,windows=len(ws),total=len(pop),
                                      rigid_wins=sum(r['lower_rmse']=='rigid' for r in ws),
                                      linear_wins=sum(r['lower_rmse']=='linear' for r in ws),
                                      ties=sum(r['lower_rmse']=='tie' for r in ws),
                                      rigid=stats([r['rigid_mm'] for r in fs]),linear=stats([r['linear_mm'] for r in fs])))
    write_csv(out/'windows.csv',windows)
    write_csv(out/'errors.csv',frames)
    (out/'summary.json').write_text(json.dumps(summaries,indent=2)+'\n')
    for r in summaries:
        print(r['trial'],r['length'],r['subset'],r['windows'],r['rigid_wins'],r['linear_wins'],
              'RMSE',r['rigid']['rmse_mm'],r['linear']['rmse_mm'],'P95',r['rigid']['p95_mm'],r['linear']['p95_mm'])


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out',type=Path)
    main(parser.parse_args().out)

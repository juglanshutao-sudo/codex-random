"""Run the predeclared within-trial occlusion replay."""
import argparse
import csv
import json
from pathlib import Path
import numpy as np
from rigid import Rig, read_trial


def stats(values):
    v = np.array(values,dtype=float)
    return {'frames':len(v),'rmse_mm':float(np.sqrt(np.mean(v*v))) if len(v) else None,
            'p95_mm':float(np.percentile(v,95)) if len(v) else None}


def main(out):
    out.mkdir(exist_ok=False,parents=True)
    trial = read_trial(Path(__file__).resolve().parent / 'samples/pelvis.c3d')
    windows, frames = [], []
    for col,label in enumerate(trial.labels):
        donors = [i for i in range(len(trial.labels)) if i != col]
        for lo in (70,140,210,280):
            for size in (5,15,30):
                hi = lo+size
                xyz = trial.xyz.copy()
                xyz[lo:hi,col] = np.nan
                gap, = Rig(xyz,col,donors,(0,45)).review(8.)
                for i,p,_,_ in gap['frames']:
                    truth = trial.xyz[i,col]
                    alpha = (i-lo+1)/(size+1)
                    linear = xyz[lo-1,col]*(1-alpha)+xyz[hi,col]*alpha
                    err = float(np.linalg.norm(p-truth)) if p is not None else None
                    frames.append([label,lo,size,i,int(not gap['reasons']),err,float(np.linalg.norm(linear-truth))])
                windows.append([label,lo,size,int(not gap['reasons']),gap['p95'],'|'.join(gap['reasons'])])
    for file,head,rows in [('windows.csv','target,start,length,accepted,holdout_p95_mm,reasons',windows),
                           ('errors.csv','target,start,length,frame,accepted,rigid_mm,linear_mm',frames)]:
        with (out/file).open('w',newline='') as f:
            w=csv.writer(f);w.writerow(head.split(','));w.writerows(rows)
    summary={}
    for length in (5,15,30):
        subset=[w for w in windows if w[2]==length]
        fs=[r for r in frames if r[2]==length]
        summary[length]={'windows':len(subset),'accepted':sum(w[3] for w in subset),
                         'rejection_rate':1-np.mean([w[3] for w in subset]),
                         'rigid_all':stats([r[-2] for r in fs if r[-2] is not None]),
                         'linear_all':stats([r[-1] for r in fs]),
                         'rigid_accepted':stats([r[-2] for r in fs if r[4]]),
                         'linear_matched':stats([r[-1] for r in fs if r[4]])}
    (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary,indent=2))

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out',type=Path)
    main(parser.parse_args().out)

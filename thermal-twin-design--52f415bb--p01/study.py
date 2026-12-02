"""Reproduce the protocol, design a schedule, or fit a measured CSV."""
import argparse
import csv
import itertools
import json
from pathlib import Path
import numpy as np
from thermal import LOW, HIGH, Profile, objective, profiled_rss, schedules, signal

CASES = [('primary',.94,4.8,.43,.012),('low-noise',1.06,4.4,.58,.003),
         ('high-noise',.94,4.8,.43,.045),('close',1.05,1.35,.52,.012),
         ('weak',.94,4.8,.06,.012),('equal',1.05,1.,.52,.012),('off-envelope',.48,12.,.43,.012)]


def save_json(path,data):
    path.write_text(json.dumps(data,indent=2,allow_nan=False)+'\n')


def save_csv(path,rows):
    with path.open('w',newline='') as file:
        w=csv.DictWriter(file,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)


def make_design(args):
    scenarios = [(f,f*r,w) for f,r,w in itertools.product(args.fast,args.ratios,args.weights)]
    times = schedules(args.budget,scenarios)
    scores = {name:objective(t,scenarios) for name,t in times.items()}
    if not np.isfinite(scores['fisher']):
        raise ValueError('no identifiable design for this envelope: Fisher information is numerically singular (relative eigenvalue threshold 1e-12)')
    return times,dict(budget=args.budget, envelope=scenarios, seconds={k:v.tolist() for k,v in times.items()},
                      worst_local_variance_per_unit_noise={k:v if np.isfinite(v) else None for k,v in scores.items()})


def do_study(args):
    if args.trials < 2: raise ValueError('study requires at least two paired trials')
    if args.seed<0: raise ValueError('seed must be nonnegative')
    times,design = make_design(args); path=args.out; path.mkdir(parents=True,exist_ok=True)
    save_json(path/'design.json',design)
    fitters={k:Profile(t) for k,t in times.items()}; records=[]; summary=[]; contrasts=[]
    dense=np.linspace(0,20,251)
    for case_i,(name,f,ratio,w,sigma) in enumerate(CASES):
        s=f*ratio; by={k:[] for k in times}
        for trial in range(args.trials):
            rng = np.random.default_rng([args.seed, case_i, trial]); noise = rng.normal(size=args.budget)
            for method,t in times.items():
                y=signal(t,f,s,w)+sigma*noise; est=fitters[method].estimate(y,sigma)
                error=max(abs(np.log(est['fast']/f)),abs(np.log(est['slow']/s)))
                curve=float(np.sqrt(np.mean((signal(dense,est['fast'],est['slow'],est['weight'])-signal(dense,f,s,w))**2)))
                bound=(est['fast']<=LOW*1.001 or est['slow']>=HIGH/1.001 or min(est['weight'],1-est['weight'])<=.001)
                covered = profiled_rss(t,y,f,s)-est['rss']<=5.991464547*sigma*sigma
                row=dict(case=name,trial=trial,method=method,truth_fast=f,truth_slow=s,truth_weight=w,sigma=sigma,
                         **est,loss=error,curve_rmse=curve,recovered=int(error<=np.log(1.25)),boundary=int(bound),covered=int(covered))
                records.append(row); by[method].append(row)
                if case_i==trial==0 and method=='fisher':
                    save_csv(path/'example.csv',[dict(time=float(x),value=float(v)) for x,v in zip(t,y)])
        for method,rows in by.items():
            summary.append(dict(case=name,method=method,trials=args.trials,**{k:float(np.mean([r[k] for r in rows])) for k in ('loss','curve_rmse','recovered','boundary','covered')}))
        ix=np.random.default_rng([args.seed,case_i,12345]).integers(args.trials,size=(4000,args.trials))
        for baseline in ('uniform','log'):
            delta=np.array([a['loss']-b['loss'] for a,b in zip(by['fisher'],by[baseline])]); low,high=np.quantile(delta[ix].mean(axis=1),[.025,.975])
            contrasts.append(dict(case=name,baseline=baseline,mean_delta=float(delta.mean()),ci_low=float(low),ci_high=float(high)))
    save_csv(path/'trials.csv',records);save_csv(path/'summary.csv',summary);save_csv(path/'contrasts.csv',contrasts)
    save_json(path/'run.json',dict(seed=args.seed,trials_per_case=args.trials,case_count=len(CASES),design_count=len(times),raw_rows=len(records)))


def main():
    p=argparse.ArgumentParser(description=__doc__); sub=p.add_subparsers(dest='command',required=True)
    design=sub.add_parser('design'); run=sub.add_parser('run'); fit=sub.add_parser('fit')
    for parser in (design,run):
        parser.add_argument('--budget',type=int,default=12); parser.add_argument('--fast',type=float,nargs='+',default=[.8,1.2]); parser.add_argument('--ratios',type=float,nargs='+',default=[3.,7.]); parser.add_argument('--weights',type=float,nargs='+',default=[.3,.7])
    run.add_argument('--trials',type=int,default=64);run.add_argument('--seed',type=int,default=17291);run.add_argument('--out',type=Path,required=True)
    fit.add_argument('csv',type=Path);fit.add_argument('--sigma',type=float,required=True)
    a=p.parse_args()
    try:
        if a.command=='run':do_study(a)
        elif a.command=='design':print(json.dumps(make_design(a)[1],indent=2,allow_nan=False))
        else:
            with a.csv.open() as source:rows=list(csv.DictReader(source))
            t=np.array([float(r['time']) for r in rows]);y=np.array([float(r['value']) for r in rows]); print(json.dumps(Profile(t).estimate(y,a.sigma),indent=2,allow_nan=False))
    except (OSError,ValueError,KeyError) as err:p.error(str(err))

if __name__=='__main__':main()

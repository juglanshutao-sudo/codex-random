"""Independent sample-budget sensitivity series, separate from the registered primary result."""
import argparse
from pathlib import Path
import numpy as np
from study import save_csv, save_json
from thermal import schedules, objective, Profile, signal

ENVELOPE = [(f, f*r, w) for f in (.8,1.2) for r in (3,7) for w in (.3,.7)]


def run(directory, budgets, trials, seed):
    if trials < 2 or seed < 0 or not budgets or len(set(budgets))!=len(budgets):
        raise ValueError("provide distinct budgets, two or more trials, and a nonnegative seed")
    rows, summary, designs = [], [], {}
    for budget in budgets:
        times = schedules(budget, ENVELOPE)
        fits = {name:Profile(t) for name,t in times.items()}
        designs[budget] = {name:t.tolist() for name,t in times.items()}
        losses = {name:[] for name in times}
        for trial in range(trials):
            noise = np.random.default_rng([seed,budget,trial]).normal(0,.012,budget)
            for name,t in times.items():
                est = fits[name].estimate(signal(t,.94,4.512,.43)+noise,.012)
                loss=max(abs(np.log(est['fast']/.94)),abs(np.log(est['slow']/4.512)))
                losses[name].append(loss)
                rows.append(dict(budget=budget,trial=trial,method=name,loss=loss,
                                 fitted_fast=est['fast'], fitted_slow=est['slow']))
        for name,t in times.items():
            delta=np.array(losses[name])-losses['fisher']
            summary.append(dict(budget=budget,method=name,local_variance=objective(t,ENVELOPE),
                                mean_loss=np.mean(losses[name]),mean_excess_over_fisher=np.mean(delta),
                                paired_standard_error=np.std(delta,ddof=1)/np.sqrt(trials)))
    directory.mkdir(parents=True,exist_ok=True)
    save_csv(directory/'trials.csv',rows)
    save_csv(directory/'summary.csv',summary)
    save_json(directory/'protocol.json',dict(seed=seed,trials=trials,noise_sigma=.012,
                                             parameters=[.94,4.512,.43],seconds=designs))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    parser.add_argument('--budgets',nargs='+',type=int,default=[6,12,24])
    parser.add_argument('--trials',type=int,default=32)
    parser.add_argument('--seed',type=int,default=91802)
    args=parser.parse_args()
    try:
        run(args.output,args.budgets,args.trials,args.seed)
    except (ValueError,OSError) as exc:
        parser.error(str(exc))

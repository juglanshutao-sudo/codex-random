"""Reproduce all training, evaluations and example rollouts, no network."""
import argparse
from pathlib import Path
from diagnostics import paired_effects, support_grid
from slope import CONDITIONS, STARTS, Learner, rollout, summary, write_csv

def run(out):
    out.mkdir(exist_ok=True,parents=True)
    trials,stats=[],[]
    for seed in (11,29,47):
        for label,agent in [("SARSA",Learner(seed)),("zero-feedback",Learner(seed,reward=0))]:
            agent.train(240)
            path=out/f"{label}.{seed}.json"
            agent.save(path)
            policy=Learner.load(path)
            assert not set(STARTS).intersection(r["start"] for r in policy.history)
            for condition in CONDITIONS:
                names=[label,"momentum"] if label=="SARSA" else [label]
                for name in names:
                    rows=[]
                    for k,s in enumerate(STARTS):
                        trace=rollout(policy,s,condition,"momentum" if name=="momentum" else "learned")
                        rows.append(dict(seed=seed,condition=condition,policy=name,trial=k,start=s,
                                         steps=len(trace),goal=trace[-1]["stop"]=="goal",
                                         max_x=max(r["next_x"] for r in trace)))
                    trials.extend(rows)
                    stats.append(dict(seed=seed,condition=condition,policy=name,**summary(rows)))
                if label=="SARSA" and seed==11:
                    for name in ("learned","momentum"):
                        write_csv(out/f"trace-{condition}-{name}.csv",rollout(policy,-.5,condition,name))
            if seed==11 and label=="zero-feedback":
                write_csv(out/"trace-zero-limit.csv",rollout(policy,-.5))
    write_csv(out/"trials.csv",trials)
    write_csv(out/"summary.csv",stats)
    write_csv(out/"paired-effects.csv",paired_effects(trials))
    grid_counts=[]
    for seed in (11,29,47):
        _,counts=support_grid(Learner.load(out/f"SARSA.{seed}.json"))
        grid_counts.extend(dict(seed=seed,kind=kind,n=n,grid_total=120*72)
                           for kind,n in counts.items())
    write_csv(out/"action-grid.csv",grid_counts)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("output",type=Path)
    run(p.parse_args().output)

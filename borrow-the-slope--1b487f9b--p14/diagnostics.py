"""Paired factorial contrasts and frozen-policy action support."""
from collections import Counter, defaultdict

GROUPS = ("standard","steep","drag","headwind")
KINDS = ("left","coast","right","tie","zero")

def paired_effects(trials):
    """One row per experimental unit. Deterministic baselines appear once."""
    by_policy=defaultdict(dict)
    for row in trials:
        seed, policy = row["seed"], row["policy"]
        if policy != "SARSA" and seed != 11:
            continue
        by_policy[seed,policy].setdefault(row["trial"],{})[row["condition"]]=row
    effects=[]
    for (seed,policy), starts in by_policy.items():
        groups=list(starts.values())
        if any(set(g)!=set(GROUPS) or len({r["start"] for r in g.values()})!=1 for g in groups):
            raise ValueError("每个起点须有四组配对评价")
        successes={c:sum(g[c]["goal"] for g in groups) for c in GROUPS}
        contrast=successes["headwind"]-successes["steep"]-successes["drag"]+successes["standard"]
        for c in GROUPS:
            lost=sum(g["standard"]["goal"] and not g[c]["goal"] for g in groups)
            gained=sum(not g["standard"]["goal"] and g[c]["goal"] for g in groups)
            effects.append(dict(policy=policy,seed=seed if policy=="SARSA" else "",
                                condition=c,n=len(groups),goals=successes[c],
                                lost_from_standard=lost,gained_from_standard=gained,
                                interaction_pp=round(100*contrast/len(groups),3) if c=="headwind" else ""))
    return effects

def support_grid(agent):
    counts=Counter({k:0 for k in KINDS})
    pixels=[]
    for j in range(72):
        v=-.07+(j+.5)*.14/72
        row=[]
        for i in range(120):
            x=-1.2+(i+.5)*1.8/120
            kind=agent.explain((x,v))["kind"]
            row.append(KINDS.index(kind))
            counts[kind]+=1
        pixels.append(row)
    return pixels,counts

"""Paired finite grid experiment. See README for exact model conventions."""
import argparse
import csv
from dataclasses import replace
import itertools
import json
from pathlib import Path

import numpy as np
from ledger import Ledger, METRICS, Scenario
from probe import DEFAULT, unit_day


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=rows[0])
        w.writeheader()
        w.writerows(rows)


def currency_tolerance(*amounts):
    """Compare computed costs in representable units of the chosen currency."""
    return 64 * abs(np.spacing(max(abs(float(x)) for x in amounts)))


def fit(model, grid=None, values=None):
    if grid is None:
        grid, values = model.tune()
    weights = model.s.weights()
    optimal, rules = model.solve()
    ledger = model.evaluate(rules)
    if abs(ledger @ weights - optimal) > currency_tolerance(ledger @ weights, optimal):
        raise ArithmeticError("Bellman and forward ledgers disagree")
    results = {"optimal": (None, rules, ledger)}
    for corrected, name in [(False, "base"), (True, "adjusted")]:
        costs = values[corrected] @ weights
        # Among numerical ties, select smallest low target then smallest high target.
        minimum = costs.min()
        k = np.flatnonzero(costs <= minimum + currency_tolerance(minimum))[0]
        if costs[k] < optimal - currency_tolerance(costs[k],optimal):
            raise ArithmeticError("heuristic below Bellman optimum")
        targets = grid[k].tolist()
        action = model.targets(*targets, corrected)
        results[name] = (targets, [action] * (model.s.days-1) + [model.no_order], values[corrected][k])
    return results


def sample(model, policies, seed, n):
    """Independent physical-unit simulation, using the same demand days for all policies."""
    s = model.s
    rng = np.random.default_rng(seed)
    regimes = np.empty((s.days, n), dtype=int)
    demands = np.empty_like(regimes)
    z = rng.integers(2, size=n)
    cdf = np.cumsum(s.probabilities, axis=1)
    for t in range(s.days):
        regimes[t] = z
        u = rng.random(n)
        j = (u[:,None] > cdf[z,:-1]).sum(axis=1)
        demands[t] = np.array(s.demand)[z,j]
        z = np.where(rng.random(n) < s.persistence, z, 1-z)
    samples = {}
    for name, (_, rules, _) in policies.items():
        # Expiry day on each physically distinct unit; days+life+1 is an empty slot.
        empty = s.days + s.life + 1
        slots = np.full((n, s.life*s.cap), empty, dtype=int)
        rank = np.arange(slots.shape[1])[None,:]
        totals = np.zeros((n, len(METRICS)))
        for t in range(s.days):
            stock_id = sum((slots == t+i).sum(axis=1) * weight
                           for i, weight in enumerate(model.weights))
            q = rules[t][regimes[t]*model.n + stock_id]
            real = slots != empty
            d = demands[t]
            lost = np.maximum(0, d-real.sum(axis=1))
            unsold = real & (rank >= d[:, None])
            expired = ((slots == t) & unsold).sum(axis=1)
            keep = unsold & (slots != t)
            held = keep.sum(axis=1)
            totals[:,0] += q
            totals[:,1] += held
            totals[:,2] += lost
            totals[:,3] += expired
            slots = np.sort(np.where(keep, slots, empty), axis=1)
            new = (rank >= held[:,None]) & (rank < (held+q)[:,None])
            slots[new] = t+s.life
        totals[:,4] = held
        samples[name] = totals
    return samples


def trace(model, rules, regimes, demands):
    s = model.s
    stock = (0,) * s.life
    rows = []
    for t, (z, demand) in enumerate(zip(regimes, demands)):
        idx = z*model.n + int(np.asarray(stock) @ model.weights)
        q = int(rules[t][idx])
        survivors, lost, waste = unit_day(stock, demand)
        held = sum(survivors)
        cost = q*s.purchase + held*s.holding + waste*s.expiry + lost*s.shortage
        if s.liquidation and t == s.days-1:
            cost += held*s.expiry
        rows.append({"day":t+1, "regime":z, "demand":demand, "ages":"|".join(map(str,stock)),
                     "order":q, "lost":lost, "expired":waste, "held":held, "day_cost":cost})
        stock = survivors + (q,)
    return rows


def stress(model, policies):
    best_gap = -np.inf
    selected = []
    for first in range(1, model.s.days-1):
        for length in range(1, min(3, model.s.days-first)+1):
            regimes = [int(first <= t < first+length) for t in range(model.s.days)]
            demand = [5 if z else 1 for z in regimes]
            paths = {n: trace(model, rules, regimes, demand) for n, (_,rules,_) in policies.items()}
            costs = {n: sum(row["day_cost"] for row in p) for n,p in paths.items()}
            gap = costs["adjusted"] - costs["optimal"]
            if not selected or gap > best_gap + currency_tolerance(gap,best_gap):
                best_gap = gap
                selected = [dict(start_day=first+1, span=length, excess=gap, policy=n, **r)
                            for n, p in paths.items() for r in p]
    return selected


def simulate_check(model, policies, seed, n):
    samples = sample(model, policies, seed, n)
    costs = {}
    rows = []
    for name, (_, _, expected) in policies.items():
        x = samples[name]
        cost = x @ model.s.weights()
        costs[name] = cost
        for j, metric in enumerate((*METRICS, "cost")):
            draws = x[:,j] if j<len(METRICS) else cost
            truth = expected[j] if j<len(METRICS) else expected @ model.s.weights()
            rows.append({"policy":name, "metric":metric, "exact":truth, "mean":draws.mean(),
                         "se":draws.std(ddof=1)/np.sqrt(n), "n":n, "seed":seed})
    diff = costs["base"]-costs["adjusted"]
    exact = (policies["base"][2]-policies["adjusted"][2]) @ model.s.weights()
    rows.append({"policy":"paired_base_minus_adjusted", "metric":"cost", "exact":exact,
                 "mean":diff.mean(), "se":diff.std(ddof=1)/np.sqrt(n), "n":n, "seed":seed})
    return rows


def plot(rows, dst):
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure
    groups = [row for row in rows if not row["liquidation"]]
    labels = [f"L{x['life']}   p={x['persistence']:.1f}   w={x['expiry']}" for x in groups]
    fig = Figure(figsize=(8.4,4.2), layout="constrained"); FigureCanvasAgg(fig)
    a, b = fig.subplots(1,2,sharey=True,gridspec_kw={"width_ratios":[1.4,1]})
    y = np.arange(len(groups))
    first = np.array([x["base"]-x["optimal"] for x in groups])
    second = np.array([x["adjusted"]-x["optimal"] for x in groups])
    a.barh(y-0.17, first, height=0.33, color="#537584", label="Stock total")
    a.barh(y+0.17, second, height=0.33, color="#b45120", label="Expiry-adjusted")
    a.set_yticks(y,labels); a.invert_yaxis()
    a.set_xlabel("Excess expected cost over optimum")
    a.legend(fontsize=8, loc="lower right")
    for i, row in enumerate(groups):
        value = 100*row["fraction_closed"]
        b.scatter(value,i,color="#304854",s=32,zorder=3)
    b.axvline(50,color="#b45120",ls="--",lw=1); b.axvline(0,color="#777",lw=0.7)
    b.set_xlabel("Gap closed (%)")
    for ax in (a,b):
        ax.grid(axis="x", alpha=0.15); ax.set_axisbelow(True)
        ax.spines[["right","top"]].set_visible(False)
    fig.suptitle("FIFO replenishment over 28 days",x=0.04,ha="left",fontweight="bold")
    fig.savefig(dst,dpi=145)


def run_batch(dst, n):
    base = Scenario.read(DEFAULT)
    dst.mkdir(parents=True,exist_ok=True)
    summaries, components, checks, traces, targets = [], [], [], [], []
    for life, p in itertools.product((3,4), (0.5,0.9)):
        model = Ledger(replace(base, life=life, persistence=p))
        grid, values = model.tune()
        for corr in (False, True):
            for (a,b), row in zip(grid, values[corr]):
                targets.append(dict(life=life,persistence=p,corrected=corr,target_low=a,target_high=b,
                                    **dict(zip(METRICS,row))))
        for waste, close in itertools.product((1,5),(False,True)):
            s = replace(model.s, expiry=waste, liquidation=close)
            case = Ledger(s)
            policies = fit(case,grid,values)
            info = dict(life=life,persistence=p,expiry=waste,liquidation=close)
            cost = {k: v[2] @ s.weights() for k,v in policies.items()}
            gap = cost["base"]-cost["optimal"]
            fraction = (cost["base"]-cost["adjusted"])/gap if gap > currency_tolerance(cost["base"], cost["optimal"]) else 0.0
            meaningful = gap >= 0.001 * cost["optimal"] and gap > currency_tolerance(cost["base"],cost["optimal"])
            summaries.append(dict(**info, **cost, gap=gap, fraction_closed=fraction,
                                  material=meaningful, supports=bool(meaningful and fraction>=0.5)))
            for name, (target, _, m) in policies.items():
                components.append(dict(**info, policy=name, target_low=target[0] if target else "",
                                       target_high=target[1] if target else "", **dict(zip(METRICS,m))))
            if not close:
                seed = 70400 + 100*life + round(10*p) + 10*waste
                checks.extend(dict(**info,**row) for row in simulate_check(case,policies,seed,n))
                traces.extend(dict(**info,**row) for row in stress(case,policies))
    for name, data in [("conditions",summaries),("components",components),("simulation",checks),
                       ("spike-traces",traces),("target-grid",targets)]:
        write_csv(dst/(name+".csv"),data)
    plot(summaries,dst/"cost-gaps.png")
    primary = [r for r in summaries if not r["liquidation"]]
    zscores = [abs(r["mean"]-r["exact"])/r["se"] for r in checks if r["se"]>0]
    print(json.dumps({"primary_support":sum(r["supports"] for r in primary),"primary_n":len(primary),
          "liquidation_support":sum(r["supports"] for r in summaries if r["liquidation"]),
          "simulation_max_abs_z":float(max(zscores)),"paths_per_condition":n},indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    batch = sub.add_parser("batch",help="run eight locked conditions plus terminal sensitivity")
    batch.add_argument("--out",type=Path,default=Path("results"))
    batch.add_argument("--samples",type=int,default=4096)
    one = sub.add_parser("case",help="fit and query a custom scenario")
    one.add_argument("--config",type=Path,default=DEFAULT)
    one.add_argument("--ages",help="on-hand units by remaining life, oldest first, e.g. 0,1,2")
    one.add_argument("--regime",choices=("low","high"),default="low")
    one.add_argument("--day",type=int,default=1)
    args = parser.parse_args()
    try:
        if args.command == "batch":
            if args.samples < 2:
                raise ValueError("sample count must be at least two")
            run_batch(args.out,args.samples)
            return
        s = Scenario.read(args.config)
        ages = tuple(map(int,args.ages.split(","))) if args.ages else (0,)*s.life
        if len(ages)!=s.life or not all(0<=x<=s.cap for x in ages) or not 1<=args.day<=s.days:
            raise ValueError("ages need one entry per lifetime in [0,cap] and day in [1,days]")
        model = Ledger(s)
        policies = fit(model)
        i = int(np.asarray(ages)@model.weights) + int(args.regime=="high")*model.n
        out = {name:{"target":target, "cost_from_empty":float(m@s.weights()),
                     **dict(zip(METRICS,m.tolist())), "query_order":int(rules[args.day-1][i])}
               for name,(target,rules,m) in policies.items()}
        print(json.dumps({"day":args.day,"ages":ages,"regime":args.regime,"policies":out},indent=2))
    except (ValueError,TypeError,OSError) as error:
        parser.exit(2,f"error: {error}\n")


if __name__ == "__main__":
    main()

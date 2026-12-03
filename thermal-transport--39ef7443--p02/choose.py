"""Temperature selection from feasible transport bounds with a fixed cross-solve budget."""
import argparse
import csv
import json
from pathlib import Path
from time import perf_counter

from run import SEEDS
from transport import Clouds, FAMILIES, exact, make_clouds, solve

# The two baselines spend their entire common entry-pass cap on one temperature.
POLICIES = {'scan': (.001, .03, .3), 'cold': (.001,), 'middle': (.03,)}
BOUND_PASSES = 12


def choose(cloud, budget=64, policy='scan', method='log'):
    if method not in ('log', 'continuation') or policy not in POLICIES:
        raise ValueError('invalid selection policy or solver')
    if not isinstance(budget,int) or not 38 <= budget <= 100000:
        raise ValueError('single-temperature-equivalent budget must be 38..100000')
    ratios = POLICIES[policy]
    costs, scale = cloud.costs()
    c = costs[0] / scale
    cap = 2*budget + 2 + BOUND_PASSES
    sweeps, extra = divmod((cap-len(ratios)*(2+BOUND_PASSES))//2, len(ratios))
    candidates = []
    start = perf_counter()
    for i, ratio in enumerate(ratios):
        allocation = sweeps + int(i < extra)
        r = solve(c, cloud.a, cloud.b, ratio, allocation, method, bounds_only=True)
        if r['status'] != 'ok':
            raise ArithmeticError(f'could not certify temperature {ratio}: {r["status"]}')
        candidates.append(dict(ratio=ratio, budget=allocation, lower=r['lower']*scale,
                               upper=r['upper']*scale, passes=r['passes']+BOUND_PASSES))
    best = min(candidates, key=lambda r: r['upper'])
    lower = max(r['lower'] for r in candidates)
    passes = sum(r['passes'] for r in candidates)
    return dict(ratio=best['ratio'], lower=lower, upper=best['upper'],
                width=best['upper']-lower, scale=scale, entry_visits=passes*c.size,
                seconds=perf_counter()-start, candidates=candidates)


def benchmark(destination):
    rows = []
    for family in FAMILIES:
        for dim in (1,2):
            for seed in SEEDS:
                cloud = make_clouds(family,dim,seed)
                for budget in (64,256,512):
                    for method in ('log','continuation'):
                        choices = {k:choose(cloud,budget,k,method) for k in POLICIES}
                        truth = exact(cloud,cloud.costs()[0][0])
                        for policy, r in choices.items():
                            fields = {k:v for k,v in r.items() if k!='candidates'}
                            rows.append(dict(family=family, dim=dim, seed=seed, budget=budget,
                                             method=method, policy=policy, **fields,
                                             exact_w2sq=truth, excess=(r['upper']-truth)/r['scale'],
                                             slack=(truth-r['lower'])/r['scale']))
    destination.parent.mkdir(parents=True,exist_ok=True)
    with destination.open('w', newline='') as dest:
        w = csv.DictWriter(dest, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    group = p.add_mutually_exclusive_group()
    group.add_argument('--cloud',type=Path)
    group.add_argument('--benchmark',type=Path,metavar='CSV')
    p.add_argument('--budget',type=int,default=64)
    p.add_argument('--method',choices=('log','continuation'),default='log')
    p.add_argument('--policy',choices=POLICIES,default='scan')
    args = p.parse_args()
    if args.benchmark:
        benchmark(args.benchmark)
    else:
        try:
            cloud = Clouds(**json.loads(args.cloud.read_text())) if args.cloud else make_clouds('unequal',2,11)
            print(json.dumps(choose(cloud,args.budget,args.policy,args.method), indent=2,allow_nan=False))
        except (OSError, ValueError, TypeError, ArithmeticError) as exc:
            p.error(str(exc))


if __name__=='__main__':
    main()

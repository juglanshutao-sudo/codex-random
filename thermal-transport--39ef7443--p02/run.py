"""Run canonical sweep or test one pair of weighted clouds. No network required."""
import argparse
import csv
import json
import math
import platform
from pathlib import Path

import numpy as np
import scipy
from transport import Clouds, FAMILIES, METHODS, exact, make_clouds, reference, solve

RATIOS = (1., .1, .03, .01, .003, .001)
BUDGETS = (32, 128, 512)
SEEDS = (11, 29, 47, 83)
MONEY = ('raw_linear', 'feasible_linear', 'primal', 'dual', 'gap')
REF_MONEY = ('ref_primal', 'ref_dual', 'ref_linear', 'ref_gap')


def rows(family, dim, seed, cloud, ratios, budgets, methods):
    costs, scale = cloud.costs()
    truth = exact(cloud, costs[0])
    if family in ('translation', 'identity') and abs(truth - (2.25 if family == 'translation' else 0)) > 1e-8:
        raise ArithmeticError('analytical W2 control failed')
    terms = list(zip(('xy','xx','yy'), costs, (cloud.a,cloud.a,cloud.b), (cloud.b,cloud.a,cloud.b)))
    for epsilon in ratios:
        prepared = []
        for name, c, a, b in terms:
            c = c / scale
            ref = reference(c, a, b, epsilon)
            for key in REF_MONEY:
                ref[key] *= scale
            prepared.append((name,c,a,b,ref))
        for budget in budgets:
            for method in methods:
                group = []
                for name,c,a,b,ref in prepared:
                    s = solve(c, a, b, epsilon, budget, method)
                    for key in MONEY:
                        if key in s:
                            s[key] *= scale
                    group.append(dict(family=family, dim=dim, seed=seed, term=name, n=len(a), m=len(b),
                                      scale=scale, ratio=epsilon, epsilon=epsilon*scale, budget=budget,
                                      method=method, exact_w2sq=truth if name=='xy' else 0., **s, **ref))
                yield from group


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--cloud', type=Path, help='JSON with x,a,y,b')
    parser.add_argument('--full', action='store_true', help='all 40 cloud pairs')
    parser.add_argument('--ratios', nargs='+', type=float, default=RATIOS)
    parser.add_argument('--budgets', nargs='+', type=int, default=BUDGETS)
    parser.add_argument('--methods', nargs='+', choices=METHODS, default=METHODS)
    args = parser.parse_args()
    if any(not math.isfinite(t) or not 1e-6 <= t <= 100 for t in args.ratios):
        parser.error('ratios must lie in [1e-6, 100]')
    if any(not 8 <= n <= 100000 for n in args.budgets):
        parser.error('budgets must lie in [8, 100000]')
    if any(len(v) != len(set(v)) for v in (args.ratios,args.budgets,args.methods)):
        parser.error('duplicate parameter')
    if args.cloud and args.full:
        parser.error('--cloud and --full are exclusive')
    if args.cloud:
        try:
            cloud = Clouds(**json.loads(args.cloud.read_text()))
        except (OSError, TypeError, ValueError) as exc:
            parser.error(str(exc))
        cases = [('custom', cloud.x.shape[1], 0, cloud)]
    else:
        cells = ((f,d,s) for f in FAMILIES for d in (1,2) for s in SEEDS) if args.full else [('unequal',2,11)]
        cases = ((f,d,s,make_clouds(f,d,s)) for f,d,s in cells)
    args.out.mkdir(parents=True, exist_ok=True)
    names = ('family dim seed term n m scale ratio epsilon budget method exact_w2sq status passes zeros '
             'seconds raw_linear marginal_l1 feasible_linear primal dual gap rounded_l1 '
             'ref_primal ref_dual ref_linear ref_gap ref_certified ref_steps').split()
    with (args.out/'terms.csv').open('w', newline='') as dest:
        writer = csv.DictWriter(dest, fieldnames=names)
        writer.writeheader()
        for params in cases:
            writer.writerows(rows(*params, args.ratios, args.budgets, args.methods))
            dest.flush()
    (args.out/'versions.json').write_text(json.dumps(dict(python=platform.python_version(),
        numpy=np.__version__, scipy=scipy.__version__, budgets=args.budgets, ratios=args.ratios,
        methods=args.methods), indent=2)+'\n')


if __name__ == '__main__':
    main()

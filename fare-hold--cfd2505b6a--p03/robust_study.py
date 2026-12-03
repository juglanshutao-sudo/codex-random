"""Reproduce the finite sensitivity sweep; optional independent full-simplex oracle."""
import argparse
from itertools import product
from pathlib import Path
from experiment import CAPACITIES, LOW_FARES, SHAPES, save_csv
from robust import minimax, read_family
from fare_hold import curve


def full_simplex(case):
    # One probability per seat count. The LP is free to mix non-neighbouring holds.
    from scipy.optimize import linprog
    rows = []
    for world in case.states:
        r = curve(case, world.truth)
        rows.append([float(max(r)-v) for v in r]+[-1])
    n = case.capacity+1
    fit = linprog([0]*n+[1], A_ub=rows, b_ub=[0]*len(rows), A_eq=[[1]*n+[0]],
                  b_eq=[1], bounds=(0,None), method="highs")
    if not fit.success:
        raise RuntimeError(fit.message)
    return fit.fun


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out",type=Path,required=True)
    ap.add_argument("--lp",action="store_true",help="额外对照所有席位的随机策略，需要 SciPy")
    args=ap.parse_args()
    rows=[]
    gap=0.
    for c,low in product(CAPACITIES,LOW_FARES):
        case=read_family(dict(capacity=c,low=low,high=10,worlds=[
            dict(name=name,demand=weights) for name,weights in SHAPES.items()]))
        r=minimax(case); m=r['mixed']
        assert m['worst']<=r['pure_worst']<=r['nominal']['worst']
        if args.lp: gap=max(gap,abs(full_simplex(case)-float(m['worst'])))
        rows.append(dict(capacity=c,low=low,pure_holds='|'.join(map(str,r['pure_holds'])),
                         pure_worst=r['pure_worst'],lower=m['lower'],upper=m['upper'],
                         probability_upper=m['probability_upper'],mixed_worst=m['worst'],
                         nominal_worst=r['nominal']['worst'],mean_worst=r['protect_mean']['worst'],
                         binding='|'.join(m['binding'])))
    assert gap<1.e-8
    save_csv(args.out,rows)
    print('场景网格',len(rows),'混合严格改善',sum(r['mixed_worst']<r['pure_worst'] for r in rows),
          '名义方案最坏损失超过纯策略最优',sum(r['nominal_worst']>r['pure_worst'] for r in rows))
    if args.lp: print('全策略单纯形 LP 最大绝对差',gap)


if __name__=='__main__':
    main()

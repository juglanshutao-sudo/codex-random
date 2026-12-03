"""Pair an unsplit DE grid with a peak-centered two-panel grid under a common cap."""
import argparse
import csv
import json
import math
from pathlib import Path

from ledger import Case, Grid, node


def series(case, grid, split):
    # Two panels get m half-intervals each; one panel gets 2*m.
    panels = 2 if split else 1
    previous = [[] for _ in range(panels)]
    calls = [0]*panels
    records = []
    oracle = case.reference_bounds()
    for level in range(grid.levels):
        m = (grid.initial << level) * (1 if split else 2)
        if panels*(2*m+1) > grid.budget:
            break
        step = grid.cutoff/m
        nodes = [node(grid.cutoff*(k/m)) for k in range(-m,m+1)]
        sums = []
        for panel in range(panels):
            values = []
            for i,(x,d,weight) in enumerate(nodes):
                if level and i % 2 == 0:
                    value = previous[panel][i//2]
                else:
                    if split:
                        # Evaluate the distance from the common cut directly.
                        # For y = logistic(pi*sinh(t)), use d for 1-y near 1.
                        length = case.center if panel == 0 else 1-case.center
                        away = (d if i >= m else 1-d) if panel == 0 else x
                        offset = length*away
                        value = (weight*length)*(case.width/(offset**2+case.width**2))
                    else:
                        value = weight*case.value(x, side=i-m, d=d)
                    calls[panel] += 1
                values.append(value)
            sums.append(step*math.fsum([values[0]/2,*values[1:-1],values[-1]/2]))
            previous[panel] = values
        estimate = math.fsum(sums)
        error = oracle.error(estimate, grid.tol)
        delta = abs(estimate-records[-1]["estimate"]) if records else None
        stop = delta is not None and delta <= grid.tol
        false_stop = False if not stop else (None if error["target"] is None else not error["target"])
        records.append(dict(layout="split" if split else "whole", level=level, step=step,
                            calls=sum(calls), calls_left=calls[0] if split else None,
                            calls_right=calls[1] if split else None,
                            estimate=estimate, reference=oracle.value(), **error,
                            delta=delta, delta_stop=stop, false_stop=false_stop))
    return records


def summary(rows):
    def first(field):
        return next((r["calls"] for r in rows if r[field] is True), None)

    return dict(calls=rows[-1]["calls"] if rows else 0,
                last_error=rows[-1]["abs_error"] if rows else None,
                first_delta_stop_calls=first("delta_stop"),
                first_false_stop_calls=first("false_stop"), first_target_calls=first("target"))


def sweep(grid, width, centers=None):
    if centers is None:
        # Sweep position in a cell of the full level-0 grid, including its nodes.
        edge = node(grid.cutoff/(2*grid.initial))[0]
        designs = [(f"phase-{p:g}",0.5+p*(edge-0.5)) for p in (0,.125,.25,.5,.75,.875,1)]
    else:
        designs = [(f"center-{i+1}",c) for i,c in enumerate(centers)]
    all_rows, cases = [], []
    for label,c in designs:
        case = Case("peak", center=c, width=width)
        summaries = {}
        for split in (False, True):
            results = series(case, grid, split)
            summaries["split" if split else "whole"] = summary(results)
            all_rows.extend(dict(id=label,center=c,width=width,**r) for r in results)
        cases.append(dict(id=label,center=c,width=width,**summaries))
    return dict(budget_per_layout=grid.budget, tol=grid.tol, cutoff=grid.cutoff,
                initial_per_split_half=grid.initial, max_levels=grid.levels,
                cases=cases, rows=all_rows)


def main():
    p=argparse.ArgumentParser(description="已知峰中心分段，与完整区间在同一总预算下比较")
    p.add_argument("--center",type=float,action="append",help="可重复；默认扫描同一初始网格单元的 7 个位置")
    p.add_argument("--width",type=float,default=1e-12)
    p.add_argument("--budget",type=int,default=4098)
    p.add_argument("--tol",type=float,default=1e-8)
    p.add_argument("--cutoff",type=float,default=5)
    p.add_argument("--initial",type=int,default=4)
    p.add_argument("--levels",type=int,default=11)
    p.add_argument("--outdir",type=Path,help="写入逐层 CSV 与参数摘要 JSON")
    args=p.parse_args()
    try:
        grid=Grid(args.cutoff,args.initial,args.levels,args.budget,args.tol)
        result=sweep(grid,args.width,args.center)
    except ValueError as exc:
        p.error(str(exc))
    print(f'width={args.width:g}   tol={args.tol:g}   total cap per layout={args.budget}')
    print("center              layout    calls   first false stop  first target    final error")
    for case in result["cases"]:
        for name in ("whole","split"):
            s=case[name]
            fmt=lambda x: "—" if x is None else str(x)
            print(f'{case["center"]:.15f}   {name:5}   {s["calls"]:5d}   '
                  f'{fmt(s["first_false_stop_calls"]):>16}  {fmt(s["first_target_calls"]):>12}    '
                  f'{fmt(s["last_error"])}')
    if args.outdir:
        args.outdir.mkdir(parents=True,exist_ok=True)
        # Write a schema even when no complete layer fits.
        columns=("id center width layout level step calls calls_left calls_right estimate reference "
                 "abs_error error_lower error_upper target delta delta_stop false_stop").split()
        with (args.outdir/"phase-layers.csv").open("w",encoding="utf-8",newline="") as f:
            writer=csv.DictWriter(f,fieldnames=columns)
            writer.writeheader()
            for row in result.pop("rows"):
                writer.writerow({k: ("unknown" if v is None and k in ("target","false_stop") else v)
                                 for k,v in row.items()})
        (args.outdir/"phase-summary.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n",
                                                       encoding="utf-8")


if __name__ == "__main__":
    main()

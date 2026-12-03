"""Inspect one CSV batch and export auditable reports and a staircase figure."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np

from rkm import completion, estimate, staircase
from subgroup import low_limit_arm


def load(path, floor):
    records = []
    ids = set()
    with path.open(encoding='utf-8-sig', newline='') as file:
        reader = csv.DictReader(file)
        fields = {'id','batch','value','limit','status'}
        if not reader.fieldnames or not fields.issubset(reader.fieldnames):
            raise ValueError("required columns: id,batch,value,limit,status")
        for line, row in enumerate(reader, 2):
            try:
                ident, batch = row['id'].strip(), row['batch'].strip()
                value, limit = float(row['value']), float(row['limit'])
                status = row['status'].strip()
                if not ident or ident in ids or not batch:
                    raise ValueError("id must be unique, batch and id nonempty")
                if not np.isfinite([value, limit]).all() or min(value, limit) < floor:
                    raise ValueError("non-finite or below physical floor")
                if status not in ('detect','lt') or (status == 'detect' and value < limit):
                    raise ValueError("status must be detect (value >= limit) or lt")
                if status == 'lt' and (value != limit or limit <= floor):
                    raise ValueError("lt requires value == limit > floor")
                records.append(dict(id=ident, batch=batch, value=value, limit=limit, status=status))
                ids.add(ident)
            except (ValueError, TypeError, AttributeError) as exc:
                raise ValueError(f"row {line}: {exc}") from exc
    if not records:
        raise ValueError("no observations")
    return records


def draw(path, s, fit, p, floor):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(8, 4.6), layout="constrained")
    levels = s.x[::-1]
    cdf = s.f[::-1]
    cap = float(levels[0])
    ax.step(levels, cdf, where="post", color="#126456", linewidth=2.1, label="Reverse KM  F(x)")
    # The step at the first observed coordinate includes its detected mass.
    ax.vlines(levels, s.f_left[::-1], cdf, color="#126456", linewidth=1.2)
    if fit['tail_mass'] > 0:
        ax.fill_between([floor, cap], 0, fit['tail_mass'], color="#d2b67b", alpha=.45,
                        label="Unlocated lower-tail mass")
    marker = s.censored > 0
    ax.scatter(s.x[marker], s.f[marker], marker="v", s=46, color="#99451f",
               zorder=3, label="Reporting limit with nondetections")
    ax.axhline(p, linestyle=":", color="#393c4a", label=f"Target p = {p:g}")
    if fit['point'] is not None:
        ax.scatter([fit['point']], [p], color="#126456", zorder=4)
    ax.set(xlabel="Concentration (input units)", ylabel="Cumulative probability", ylim=(0,1.04))
    ax.set_xlim(left=floor)
    ax.grid(axis="y", alpha=.18)
    ax.legend(loc="lower right", fontsize=8)
    fig.savefig(path, dpi=160)
    plt.close(fig)


def run(args):
    rows = load(args.csv, args.floor)
    vals = np.array([r['value'] for r in rows])
    detected = np.array([r['status'] == 'detect' for r in rows])
    stair = staircase(vals, detected)
    fit = estimate(stair, args.p, args.floor)
    report = dict(n=len(rows), nondetects=int(sum(~detected)), p=args.p, floor=args.floor,
                  rkm=fit, sample_completion=completion(vals, detected, args.p, args.floor),
                  threshold_audit=[r for r in rows if r['status'] == 'lt'])
    if args.independent_low_limit is not None:
        report['prespecified_low_limit_arm']=low_limit_arm(
            vals,detected,[r['limit'] for r in rows],args.independent_low_limit,args.p,args.floor)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out/'report.json').write_text(json.dumps(report, indent=2, ensure_ascii=False,
                                                 allow_nan=False)+'\n')
    with (args.out/'steps.csv').open('w', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(["x","risk","detected","nondetect","F_x","F_x_minus","lower95_x_minus","upper95_x_minus"])
        writer.writerows(zip(stair.x,stair.risk,stair.events,stair.censored,stair.f,stair.f_left,stair.lower,stair.upper))
    draw(args.out/'staircase.png', stair, fit, args.p, args.floor)
    print(json.dumps({k:v for k,v in report.items() if k!='threshold_audit'}, ensure_ascii=False))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('csv', type=Path)
    parser.add_argument('--p', type=float, default=.1)
    parser.add_argument('--floor', type=float, default=0.)
    parser.add_argument('--independent-low-limit',type=float,
                        help='prespecified reporting limit with exogenous assignment; estimate a separate arm')
    parser.add_argument('--out', type=Path, required=True)
    try:
        run(parser.parse_args())
    except (ValueError, OSError) as exc:
        parser.exit(2, f"input/output error: {exc}\n")

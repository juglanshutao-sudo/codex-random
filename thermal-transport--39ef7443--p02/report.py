"""Read run.py outputs, compute intervals and produce a figure from the selected family."""
import argparse
import csv
import gzip
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
import numpy as np


def read_terms(path):
    path = Path(path)
    source = path/'terms.csv'
    handle = source.open() if source.exists() else gzip.open(path/'terms.csv.gz', 'rt')
    with handle:
        for raw in csv.DictReader(handle):
            row = dict(raw)
            for k in row.keys() - {'family','method','term','status','ref_certified'}:
                row[k] = float(row[k]) if row[k] else np.nan
            row['ref_certified'] = row['ref_certified'] == 'True'
            yield row


def derive(triple):
    x, a, b = [triple[n] for n in ('xy','xx','yy')]
    key = {k:x[k] for k in ('family','dim','seed','ratio','budget','method','scale','exact_w2sq')}
    w = x['exact_w2sq']
    result = dict(**key, xy_ok=x['status']=='ok', all_ok=all(z['status']=='ok' for z in (x,a,b)),
                  cross_entry_visits=x['passes']*x['n']*x['m'],
                  all_entry_visits=sum(z['passes']*z['n']*z['m'] for z in (x,a,b)),
                  all_seconds=sum(z['seconds'] for z in (x,a,b)),
                  marginal=x['marginal_l1'], linear_excess=x['feasible_linear']-w,
                  raw_excess=x['raw_linear']-w,
                  reg_bias_lo=x['ref_dual']-w, reg_bias_hi=x['ref_primal']-w,
                  stop_lo=max(0.,x['primal']-x['ref_primal']) if x['status']=='ok' else np.nan,
                  stop_hi=x['primal']-x['ref_dual'], ref_cross_cert=x['ref_certified'],
                  ref_all_cert=all(z['ref_certified'] for z in (x,a,b)))
    result.update(s_est=x['primal']-(a['primal']+b['primal'])/2,
                  s_lo=x['dual']-(a['primal']+b['primal'])/2,
                  s_hi=x['primal']-(a['dual']+b['dual'])/2,
                  s_ref_lo=x['ref_dual']-(a['ref_primal']+b['ref_primal'])/2,
                  s_ref_hi=x['ref_primal']-(a['ref_dual']+b['ref_dual'])/2)
    return result


def write(path, rows):
    with path.open('w', newline='') as out:
        writer = csv.DictWriter(out, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def aggregate(results):
    cells = defaultdict(list)
    for r in results:
        cells[tuple(r[k] for k in ('family','dim','method','budget','ratio'))].append(r)
    out = []
    for (family, dim, method, budget, ratio), runs in cells.items():
        good = [r for r in runs if r['xy_ok']]
        def median(field, scaled):
            return float(np.median([r[field]/(r['scale'] if scaled else 1.) for r in good])) if good else np.nan
        out.append(dict(family=family, dim=dim, method=method, budget=budget, ratio=ratio,
                        n=len(runs), ok=len(good), median_excess=median('linear_excess', True),
                        median_l1=median('marginal', False)))
    return out


def chart(cells, path, family, dim):
    cells = [r for r in cells if r['family']==family and r['dim']==dim]
    if not cells:
        raise ValueError('no cells matching requested family and dimension')
    methods = list(dict.fromkeys(r['method'] for r in cells))
    budgets = sorted({r['budget'] for r in cells})
    fig, axes = plt.subplots(1,len(methods),figsize=(4.2*len(methods),4.2), sharey=True, squeeze=False)
    for ax, method in zip(axes.flat, methods):
        for budget in budgets:
            line = sorted((r for r in cells if (r['method'],r['budget'])==(method,budget)), key=lambda r:r['ratio'])
            valid = [r for r in line if r['n']==r['ok']]
            xx = [r['ratio'] for r in line]
            yy = [max(1e-12,r['median_excess']) if r in valid else np.nan for r in line]
            ax.loglog(xx, yy, marker='o', label=f'B = {budget:g}', ms=5)
        ax.set_title(method.capitalize(), loc='left', weight='bold')
        ax.set_xlabel('Temperature / cost scale')
        ax.grid(True, alpha=.18, which='major')
        ax.spines[['top','right']].set_visible(False)
    axes.flat[0].set_ylabel('Median feasible cost excess / scale')
    axes.flat[-1].legend(frameon=False)
    fig.suptitle(f'{family.capitalize()} clouds in {dim}D', x=.07, ha='left', fontsize=16, weight='bold')
    fig.text(.07,.015,'Complete seed sets only. Values below 1e−12 are displayed at the floor.', fontsize=9)
    fig.tight_layout(rect=(0,.06,1,.95))
    fig.savefig(path, dpi=145)
    plt.close(fig)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('directory',type=Path)
    p.add_argument('--family')
    p.add_argument('--dim', type=int)
    args = p.parse_args()
    triples = defaultdict(dict)
    for r in read_terms(args.directory):
        key = tuple(r[k] for k in ('family','dim','seed','ratio','budget','method'))
        triples[key][r['term']] = r
    results = [derive(v) for v in triples.values()]
    if not results:
        p.error('no data')
    summary = aggregate(results)
    write(args.directory/'comparisons.csv',results)
    write(args.directory/'cells.csv',summary)
    family = args.family or ('unequal' if any(r['family']=='unequal' for r in results) else results[0]['family'])
    dims = [r['dim'] for r in results if r['family']==family]
    if not dims:
        p.error('family absent')
    chart(summary, args.directory/'temperature.png', family, args.dim or int(max(dims)))
    print(f"{len(results)} cross/self triples; {sum(r['all_ok'] for r in results)} fully finite. "
          f"Plotted {family}, dimension {args.dim or int(max(dims))}.")


if __name__=='__main__':
    main()

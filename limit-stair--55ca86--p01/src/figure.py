"""Compare coverage with interval availability on separate axes, from the saved table."""
import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("summary",type=Path)
parser.add_argument("out",type=Path)
args=parser.parse_args()
with args.summary.open() as source:
    rows=list(csv.DictReader(source))
fig, axes=plt.subplots(1,2,figsize=(9,3.8),layout='constrained',sharey=True)
palette={'reverse_KM':'#14675c','half_limit':'#a34c25','complete_oracle':'#56507c'}
for ax,metric,title in zip(axes,['coverage','two_sided'],['Interval coverage','Both endpoints data-supported']):
    for method,color in palette.items():
        group=[r for r in rows if r['law']=='lognormal' and r['mode']=='independent2' and r['method']==method]
        group.sort(key=lambda r:int(r['n']))
        ax.errorbar([int(r['n']) for r in group],[float(r[metric]) for r in group],
                    yerr=[1.96*float(r[metric+'_mcse']) for r in group],marker='o',color=color,
                    ls='--' if method=='complete_oracle' else '-',alpha=.9,
                    label=method.replace('_',' '),capsize=3)
    ax.set(title=title,xlabel='Sample size',xscale='log',ylim=(-.03,1.055))
    ax.set_xticks([int(r['n']) for r in group], [r['n'] for r in group])
    ax.grid(axis='y',alpha=.18)
axes[0].axhline(.95,color='#666',linestyle=':',linewidth=1)
axes[0].set_ylabel('Fraction of replicates')
axes[0].legend(fontsize=8,loc='lower left')
fig.savefig(args.out,dpi=160)

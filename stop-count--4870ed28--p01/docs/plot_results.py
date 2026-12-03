"""Regenerate the paper figure. Optional dependency: matplotlib."""
import csv
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

here = Path(__file__).resolve().parent
with (here.parent/'data/summary.csv').open() as f:
    rows = [r for r in csv.DictReader(f)
            if r['design']=='capped' and r['r']=='3' and r['cap']=='12']
x = [float(r['p']) for r in rows]
fig, (left,right) = plt.subplots(1,2,figsize=(9,3.8),layout='constrained')
for key,label,style,color in [('cover_stop','Stopping-order exact','o','#12645e'),
                              ('cover_fixed_cp','Fixed-sample CP','x','#8b4513'),
                              ('cover_wald','Wald','s','#6e548a')]:
    left.plot(x,[float(r[key]) for r in rows],marker=style,linestyle='none',
              label=label,color=color,markersize=7)
left.axhline(.95,ls='--',color='#7d8586',lw=.8)
left.set(ylabel='Coverage',ylim=(0,1.05))
left.yaxis.set_major_formatter(PercentFormatter(1))
for key,label,style,color in [('mse_proportion','Terminal fraction','o','#12645e'),
                              ('mse_conditional','Conditional estimate','x','#8b4513')]:
    right.plot(x,[float(r[key]) for r in rows],marker=style,linestyle='none',
               label=label,color=color,markersize=7)
right.set(ylabel='Mean squared error')
for ax in (left,right):
    ax.set(xlabel='True success probability (%)',xticks=x,
           xticklabels=[str(round(100*p)) for p in x])
    ax.grid(axis='y',alpha=.2)
    ax.spines[['right','top']].set_visible(False)
    ax.legend(frameon=False,fontsize=8)
fig.suptitle('Stop on 3 successes or 12 trials',fontsize=14)
# Verify the two closest labels at the publication size, on both axes.
fig.set_dpi(150)
fig.canvas.draw()
for ax in (left,right):
    boxes = [tick.get_window_extent() for tick in ax.get_xticklabels()]
    gap = min(b.x0 - a.x1 for a,b in zip(boxes,boxes[1:]))
    if gap < 4:
        raise RuntimeError(f'Insufficient horizontal tick separation: {gap:.1f} pixels')
    print(f'{ax.get_ylabel()}: closest x labels separated by {gap:.1f} px')
fig.savefig(here/'coverage-risk.png',dpi=150,metadata={'Software':'stop-count'})

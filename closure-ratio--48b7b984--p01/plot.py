"""Optional: render the saved sweep and full sample using matplotlib."""
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

root = Path(__file__).resolve().parent
with (root/'evidence/v0/sweep.csv').open() as stream:
    sweep = list(csv.DictReader(stream))
views = json.loads((root/'demo/budget.json').read_text())['views']
fig, (left, right) = plt.subplots(1,2,figsize=(10,4.2),layout='constrained')
styles = [('#a34026','Four parts'),('#166578','Rent removed')]
for i,(color,label) in enumerate(styles):
    left.plot([int(r['k']) for r in sweep],[float(r[('full_r','without_D_r')[i]]) for r in sweep],
              color=color,label=label,linewidth=2.5,linestyle=['-','--'][i])
    rows = views[i]['rows']
    right.scatter([float(r['percent']['food']) for r in rows],
                  [float(r['percent']['transport']) for r in rows],
                  color=color,label=label,s=[75,48][i],marker=['o','x'][i],alpha=.85)
left.axhline(0,color='#444',linewidth=.8)
left.axvline(50,color='#777',linestyle=':',linewidth=.8)
left.annotate('First r ≥ 0.5 at 50',xy=(50,.5),xytext=(65,.14),
              arrowprops=dict(arrowstyle='->',color='#555'),fontsize=9)
left.set(xlabel='Rent of units 4–6 (units 1–3 fixed at 2)',ylabel='Pearson correlation',
         title='Changing one budget category',ylim=(-1.08,1))
right.set(xlabel='Food share (%)',ylabel='Transport share (%)',title='The same six units at rent = 160')
for ax in (left,right):
    ax.spines[['top','right']].set_visible(False)
    ax.grid(alpha=.15)
left.legend(frameon=False,loc='upper left')
right.legend(frameon=False,loc='lower right')
fig.savefig(root/'demo/closure.png',dpi=145)

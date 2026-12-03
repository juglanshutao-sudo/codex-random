"""Render the registered primary comparison and a paired budget sweep."""
import csv
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

out = Path(__file__).parent/'evidence'
primary = json.loads((out/'primary.json').read_text())['primary']
rows = list(csv.DictReader((out/'frontier.csv').open()))
fig, (ax, bx) = plt.subplots(1, 2, figsize=(10, 4.3), layout='constrained')
for i, p in enumerate(primary):
    ax.plot([p['adaptive'], p['fixed']], [i, i], color='#a8a7a3', lw=2)
ax.scatter([p['fixed'] for p in primary], range(9), facecolors='white', edgecolors='#21586d',
           zorder=3, s=48, label='Best fixed table')
ax.scatter([p['adaptive'] for p in primary], range(9), color='#b2391c', zorder=4, s=16, label='Adaptive')
ax.set_yticks(range(9), [p['loop'] for p in primary])
ax.invert_yaxis()
ax.set(xlabel='Worst interval error (cents)', title='Paired loops at an 8-cent root budget')
ax.legend(loc='upper right', fontsize=9)
sub = [r for r in rows if r['loop']=='BC-3']
for key, color, name in [('equal_worst','#88837c','12-tone equal'),('fixed_worst','#21586d','Best fixed table'),
                         ('adaptive_worst','#b2391c','Adaptive')]:
    bx.plot([float(r['budget']) for r in sub],[float(r[key]) for r in sub],'-o',
            color=color, label=name, markersize=3)
bx.set(xlabel='Root budget (cents)', ylabel='Worst interval error (cents)', title='Three modulations on bridges B and C')
bx.legend(fontsize=9)
for panel in (ax, bx):
    panel.grid(axis='x', alpha=.18)
    panel.spines[['top','right']].set_visible(False)
fig.savefig(out/'frontier.png', dpi=150)

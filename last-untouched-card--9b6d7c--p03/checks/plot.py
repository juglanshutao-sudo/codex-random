"""Optional rendering dependency: matplotlib. Run from the project root."""
import csv
from fractions import Fraction
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

here = Path('evidence')
with (here/'sweep'/'distances.csv').open() as stream:
    rows = [r for r in csv.DictReader(stream) if r['n'] == '7']
steps = [int(r['step']) for r in rows]
colors = ['#104a65', '#be4e1a', '#755998']
fig, ax = plt.subplots(figsize=(7.5, 3.8), layout='constrained')
for field, label, color, marker in zip(('tv','separation','tail_n'),
        ('Total variation','Separation = tail for 6 cards','Tail for all 7 cards'), colors,
        ('o','s','^')):
    values = [float(Fraction(r[field])) for r in rows]
    ax.plot(steps, values, color=color, marker=marker, ms=3.4, lw=1.7, label=label)
    crossing = next(i for i, value in enumerate(values) if value <= .25)
    ax.plot(crossing, values[crossing], marker=marker, ms=8, mfc='white', mec=color, mew=2)
    ax.annotate(str(crossing), (crossing, values[crossing]), xytext=(4, 8),
                textcoords='offset points', color=color, weight='bold')
ax.axhline(.25, color='#6d7074', lw=1, ls='--', zorder=0)
ax.set(xlim=(-.4, 24.5), ylim=(-.04,1.05), xlabel='Uniform random-to-top moves',
       ylabel='Distance or tail probability', title='When does a seven-card deck cross 1/4?')
ax.set_xticks(range(0,25,2))
ax.set_yticks([0,.25,.5,.75,1])
ax.spines[['top','right']].set_visible(False)
ax.legend(frameon=False, loc='upper right', fontsize=9)
fig.savefig(here/'seven-card.png', dpi=160)

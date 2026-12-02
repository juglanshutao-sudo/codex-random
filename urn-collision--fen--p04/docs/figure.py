"""Render the archived V3 comparison with matplotlib 3.10 (optional)."""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

directory = Path(__file__).resolve().parents[1] / 'evidence'
with (directory / 'conditioned.csv').open() as stream:
    records = list(csv.DictReader(stream))
fig, axes = plt.subplots(1, 2, figsize=(9, 3.5), sharey=True, layout='constrained')
for axis, name, title in zip(axes, ['uniform365', 'hotspot365'],
                            ['Equal weights', 'One category holds 30% of mass']):
    rows = [r for r in records if r['case'] == name]
    for field, label, color, style in [('exact','Exact survival','#242728','-'),
                                       ('baseline','Pair Poisson','#bc432d','--'),
                                       ('conditioned','Conditioned','#147c79',':')]:
        axis.plot([int(r['n']) for r in rows], [float(r[field]) for r in rows],
                  label=label, color=color, linestyle=style, linewidth=2)
    axis.set(xlabel='Number of draws', title=title, xlim=(0,60), ylim=(0,1.03))
    axis.spines[['top','right']].set_visible(False)
axes[0].set_ylabel('Probability of no repeat')
axes[1].legend(frameon=False)
fig.savefig(directory / 'survival.png', dpi=145)

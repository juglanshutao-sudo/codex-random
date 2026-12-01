"""Plot all recorded seed-level effective-pop ratios. Requires Matplotlib."""
import csv
import statistics
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

rows = list(csv.DictReader(Path('evidence/seeds.csv').open()))
names = ['primary', 'bridge', 'sparse', 'global', 'equal']
labels = ['Local edits', 'Bridge cut', 'Sparse grid', 'Global weights', 'Equal weights']
fig, ax = plt.subplots(figsize=(8.3, 4.1), layout='constrained')
for i, name in enumerate(names):
    values = sorted(float(r['edited_ratio']) for r in rows if r['condition'] == name)
    # Thin vertical spread distinguishes nearly coincident seeds.
    levels = [i + .3*(j/(len(values)-1)-.5) for j in range(len(values))]
    ax.scatter(values, levels, s=16, color='#237b82', alpha=.82)
    med = statistics.median(values)
    ax.plot([med, med], [i-.22, i+.22], color='#19374d', linewidth=2)
ax.axvline(.5, color='#bf5b28', linestyle='--', label='Primary threshold')
ax.axvline(1, color='#40464b', linestyle=':', label='Equal work')
ax.set_yticks(range(len(labels)), labels)
ax.invert_yaxis()
ax.set(xlabel='Effective queue pops per update stream, LPA* / fresh A*',
       title='Repair work changes with the scope of the edit')
ax.legend(frameon=False, loc='lower right')
ax.spines[['right','top']].set_visible(False)
fig.savefig('evidence/pop-ratios.png',dpi=165)

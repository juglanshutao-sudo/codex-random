"""Plot median absolute relative error in the registered pinned-beam experiment."""
import csv
from pathlib import Path

import matplotlib.pyplot as plt


root = Path(__file__).resolve().parent / 'results'
with (root/'metrics.csv').open() as file:
    rows = [r for r in csv.DictReader(file) if r['group']=='pooled' and float(r['amplitude'])>0]

styles = {'string': ('#7A6049', 's', 'String • first mode'),
          'two': ('#B6502F', 'o', 'Beam • two modes'),
          'four': ('#176D77', 'D', 'Beam • four modes')}
fig, axes = plt.subplots(1, 2, figsize=(8.5,4.6), constrained_layout=True)
for ax, parameter, subtitle in zip(axes, ('tension','rigidity'), ('Tension T','Flexural rigidity EI')):
    for method, (color, marker, label) in styles.items():
        group = sorted((r for r in rows if r['parameter']==parameter and r['method']==method),
                       key=lambda r:float(r['amplitude']))
        if group:
            ax.plot([.1,.5,2], [100*float(r['median_abs']) for r in group],
                    color=color, marker=marker, markersize=6, linewidth=2, label=label)
    ax.set(xscale='log', yscale='log', title=subtitle, xlabel='Frequency jitter bound (±%)',
           ylabel='Median absolute relative error (%)')
    ax.set_xticks([.1,.5,2], ['0.1','0.5','2']); ax.grid(axis='y',which='major',alpha=.25)
    ax.spines[['top','right']].set_visible(False)
handles, names = axes[0].get_legend_handles_labels()
fig.legend(handles, names, loc='outside lower center', ncols=3, frameon=False, fontsize=9)
fig.suptitle('Pinned span · 9 geometries × 3 loads, 256 spectra per case and noise level', fontsize=12)
fig.savefig(root/'noise-errors.png', dpi=165)

"""Redraw the pre-registered 400 µε span scan. Optional dependency: matplotlib."""
import csv
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent
with (ROOT / 'evidence/study/summary.csv').open() as infile:
    rows = [row for row in csv.DictReader(infile)
            if float(row['strain_ue']) == 400 and row['method'] == 'corrected']
fig, axes = plt.subplots(1, 3, figsize=(11, 4.3), layout='constrained')
fig.suptitle('Six reflections, three calibration offsets', fontsize=17, weight='bold')
colors = ['#265388', '#B24F1F', '#773F6A']
for bias, color in zip(sorted({float(r['bias_mrad']) for r in rows}), colors):
    sample = sorted((r for r in rows if float(r['bias_mrad']) == bias),
                    key=lambda r: float(r['span_deg']))
    for ax, metric in zip(axes, ['d_med_nm', 'e_med_ue', 'invalid_fraction']):
        values = [float(r[metric]) * (100 if metric == 'invalid_fraction' else 1) for r in sample]
        ax.plot([float(r['span_deg']) for r in sample], values, 'o-', color=color,
                markersize=4, linewidth=2, label=f'{bias:+g} mrad')
for ax, title in zip(axes, ['Domain-size error (nm)', 'Microstrain error (µε)', 'Invalid fits (%)']):
    ax.set_title(title, loc='left', fontsize=12, pad=8)
    ax.set_xlabel('Span in 2θ (degrees)')
    ax.grid(axis='y', alpha=.22)
    ax.spines[['top','right']].set_visible(False)
axes[0].set_yscale('log')
axes[0].legend(title='Standard offset', frameon=False, fontsize=9)
axes[2].set_ylim(-2, 102)
fig.text(.5, -.04, 'D = 80 nm   •   ε = 400 µε   •   500 paired trials   •   Median errors over valid fits', ha='center')
fig.savefig(ROOT/'evidence/span-scan.png', dpi=160, bbox_inches='tight', pad_inches=.2)

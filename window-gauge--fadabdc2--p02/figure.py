"""Render the two registered comparisons from summary.json (optional Matplotlib)."""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.lines import Line2D

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('summary', type=Path)
parser.add_argument('out', type=Path)
args = parser.parse_args()
summary = json.loads(args.summary.read_text())
scores = summary['workload_means']

colors = {'stratified': '#086b67', 'pooled': '#be5425', 'periodic': '#555d88'}
markers = {'stratified': 'o', 'pooled': 's', 'periodic': '^'}
names = ('sawtooth', 'switch37', 'gaussian', 'tied')
fig, (left, right) = plt.subplots(1, 2, figsize=(10, 4.9), gridspec_kw={'width_ratios': [1.3, 1]})
fig.subplots_adjust(left=.13, right=.97, top=.68, bottom=.2, wspace=.38)
fig.text(.055, .93, 'Window Gauge', fontsize=10, color='#086b67', weight='bold')
fig.text(.055, .844, 'Stratification lowers rank error on both ordered traces', fontsize=19, weight='bold')
for method, color in colors.items():
    for i, work in enumerate(names):
        offset = {'stratified': -.16, 'pooled': 0, 'periodic': .16}[method]
        left.scatter(100 * scores[f'{work}/8/{method}/all'], i+offset,
                     color=color, marker=markers[method], s=38, zorder=3)
    budgets = [4, 8, 16]
    ordered_errors = [50 * sum(scores[f'{w}/{b}/{method}/all'] for w in names[:2]) for b in budgets]
    right.plot(budgets, ordered_errors, marker=markers[method], color=color, lw=1.4, markersize=5)
left.set_yticks(range(4), ['Sawtooth', 'Switch / 37', 'Gaussian', 'Tied integers'])
left.set_ylim(3.6, -.6)
left.set_xlim(0, 5.1)
left.set_xlabel('Mean absolute rank error (% of window)')
left.set_title('Eight slots per 128 arrivals', loc='left', fontsize=11)
right.set_xticks([4, 8, 16])
right.set_xlabel('Record slots per 128 arrivals')
right.set_ylabel('Mean rank error (%)')
right.set_ylim(0, 7)
right.set_title('Two ordered workloads combined', loc='left', fontsize=11)
for ax in (left, right):
    ax.set_axisbelow(True)
    ax.grid(axis='x' if ax is left else 'y', color='#e0e4e2', lw=.7)
    for side in ('right', 'top'):
        ax.spines[side].set_visible(False)
    for side in ('left', 'bottom'):
        ax.spines[side].set_color('#a7b3af')
    ax.tick_params(length=3, color='#a7b3af', labelsize=9)
handles = [Line2D([0], [0], color=c, marker=markers[m], ls='', label=m.capitalize()) for m,c in colors.items()]
fig.legend(handles=handles, ncol=3, loc='center right', bbox_to_anchor=(.97, .77),
           frameon=False, fontsize=9, columnspacing=1.2)
fig.text(.055, .04, '24 paired seeds   ·   p50, p90, p99   ·   199 variable-width queries per stream and budget', fontsize=9, color='#485550')
fig.savefig(args.out, dpi=150, facecolor='white')

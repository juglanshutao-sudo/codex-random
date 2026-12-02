"""Rebuild the research figure. Optional dependency: matplotlib 3.10.8."""
import csv
from argparse import ArgumentParser
from collections import defaultdict
from pathlib import Path
from statistics import mean

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

parser = ArgumentParser(description=__doc__)
parser.add_argument('summary', type=Path)
parser.add_argument('output', type=Path)
args = parser.parse_args()
group = defaultdict(list)
with args.summary.open() as stream:
    for row in csv.DictReader(stream):
        group[int(row['stem']), row['kind']].append(row)
stems = sorted({stem for stem, _ in group})


def series(metric, kind='hit'):
    return [mean(float(r[metric]) for r in group[stem, kind]) for stem in stems]


ink, blue, orange = '#172d36', '#147d7f', '#bf6427'
fig, axes = plt.subplots(1, 2, figsize=(9.6, 3.8), layout='constrained')
ax, bx = axes
for chart in axes:
    chart.spines[['top', 'right']].set_visible(False)
    chart.grid(axis='y', alpha=.2)
    chart.set_axisbelow(True)
    chart.set_xticks(stems)
    chart.set_xlabel('Shared stem (code points)')
for name, color in [('trie', ink), ('radix', blue)]:
    ax.plot(stems, series(name + '_nodes'), 'o-', color=color, label=name)
ax.set_title('A   Dictionary structure', loc='left', fontweight='bold')
ax.set_ylabel('Nodes (including root)')
ax.legend(frameon=False)
bx.plot(stems, series('trie_dispatches'), 'o-', color=ink, label='Trie · hit / late miss')
bx.plot(stems, series('radix_dispatches'), 's-', color=blue, label='Radix · hit / late miss')
bx.plot(stems, series('radix_dispatches', 'early'), '^--', color=orange, label='Both · first-symbol miss')
bx.set_ylabel('Mean dispatches per query')
bx.set_ylim(0, 26)
bx.set_title('B   Lookup work', loc='left', fontweight='bold')
bx.legend(frameon=False, loc='center right', fontsize=9)
fig.savefig(args.output, dpi=150, metadata={'Software': 'prefix-trial'})

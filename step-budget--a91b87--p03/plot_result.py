"""Optional chart rendering, verified under Matplotlib 3.10.8."""
import argparse
import csv
import json
from fractions import Fraction
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


def plot(directory):
    case = json.loads((directory / 'largest-gap.json').read_text())
    with (directory / 'cells.csv').open() as source:
        cells = list(csv.DictReader(source))
    fig, (signal, summary) = plt.subplots(2, 1, figsize=(9, 7.5), constrained_layout=True)
    samples = case['samples']
    signal.plot([i + .5 for i in range(len(samples))], samples, '.-', color='#556272',
                label='Observed', markersize=4, linewidth=1)
    for method, color, style in [('greedy', '#c06716', '--'), ('exact', '#007779', '-')]:
        parts = case[method]['segments']
        edges = [0] + [part['end'] for part in parts]
        heights = [float(Fraction(part['mean'])) for part in parts]
        signal.stairs(heights, edges, baseline=None, linewidth=2.3, linestyle=style,
                      color=color, label=method.title())
    signal.set(title=f"Largest observed gap: {case['family'].replace('_', ' ')}, seed {case['seed']}, K={case['k']}",
               ylabel='Synthetic load (W)', xlabel='Sample boundary')
    signal.legend(frameon=False, ncol=3)
    labels = ['Broad steps', 'Ramp + appliance', 'Paired peaks']
    for i, (n, k, color) in enumerate([(48, 3, '#1d536e'), (96, 3, '#437d98'),
                                       (48, 6, '#7b4c95'), (96, 6, '#ad8dbd')]):
        gains = [100 * float(r['median_gain']) for r in cells if int(r['n']) == n and int(r['k']) == k]
        summary.bar([x + (i - 1.5) * .18 for x in range(3)], gains, width=.17,
                    color=color, label=f'n={n}, K={k}')
    summary.axhline(10, color='#784712', linewidth=1, linestyle=':', label='10% threshold')
    summary.set(xticks=range(3), xticklabels=labels, ylim=(0, 33),
                ylabel='Median SSE reduction (%)', title='Median improvement across all 16 seeds per group')
    summary.legend(frameon=False, fontsize=9, ncol=2)
    for ax in (signal, summary):
        ax.spines[['top', 'right']].set_visible(False)
    fig.savefig(directory / 'comparison.png', dpi=135)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    plot(parser.parse_args().directory)

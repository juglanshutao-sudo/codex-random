"""Render the paper-style evidence figure from the saved experiment data."""
import argparse
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

from damage import Frame

TEAL, ORANGE, INK = '#007a75', '#c86a31', '#192f40'


def map_panel(ax, frame, row, label, color):
    ax.set(xlim=(-0.25, 8.25), ylim=(8.25, -0.25), aspect='equal',
           xticks=range(9), yticks=range(9))
    ax.grid(color='#d7dfe1', linewidth=0.7)
    ax.set_axisbelow(True)
    for l, t, r, b in json.loads(row['boxes']):
        ax.add_patch(Rectangle((l, t), r-l, b-t, facecolor=color, alpha=0.17))
        ax.add_patch(Rectangle((l, t), r-l, b-t, fill=False, edgecolor=color, linewidth=2))
    for name, (l, t, r, b) in zip("ABCD", frame.rects, strict=True):
        ax.add_patch(Rectangle((l, t), r-l, b-t, facecolor=INK))
        ax.text((l+r)/2, (t+b)/2, name, ha='center', va='center', color='white', size=9)
    ax.set_title(label, loc='left', weight='bold')
    ax.set_xlabel(f"{row['regions']} regions   /   {row['fill_pixels']} pixel fills   /   cost {row['cost']}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path, nargs='?', default=Path('evidence'))
    dest = parser.parse_args().directory
    summary = json.loads((dest / 'summary.json').read_text())
    frames = json.loads((dest / 'frames.json').read_text())['frames']
    frame = Frame(next(f['rects'] for f in frames if f['id'] == 'witness'))
    with (dest / 'conditions.csv').open(newline='') as f:
        witness = {r['method']: r for r in csv.DictReader(f)
                   if r['frame'] == 'witness' and r['penalty'] == '24'}
    plt.rcParams.update({'font.size': 10, 'axes.spines.top': False, 'axes.spines.right': False,
                         'axes.labelcolor': INK, 'text.color': INK, 'axes.titlecolor': INK})
    fig = plt.figure(figsize=(10, 8.4), layout='constrained')
    grid = fig.add_gridspec(2, 2, height_ratios=(1.22, 1))
    fig.suptitle('Damage Atlas  /  the cost of merging redraw regions', fontsize=17, weight='bold')
    map_panel(fig.add_subplot(grid[0, 0]), frame, witness['greedy'],
              'A   Greedy partition', ORANGE)
    map_panel(fig.add_subplot(grid[0, 1]), frame, witness['exact'],
              'B   Exact partition', TEAL)
    bars = fig.add_subplot(grid[1, 0])
    by_price = summary['by_penalty']
    small = [r['conditions']-r['greedy_optimal']-r['above_or_at_5pct'] for r in by_price]
    large = [r['above_or_at_5pct'] for r in by_price]
    x = list(range(len(by_price)))
    bars.bar(x, small, color='#9db8b6', label='Gap below 5%')
    bars.bar(x, large, bottom=small, color=ORANGE, label='Gap at least 5%')
    bars.set(xticks=x, xticklabels=[r['penalty'] for r in by_price],
             xlabel='Setup cost per region (pixel equivalents)',
             ylabel='Suboptimal cases out of 64', ylim=(0, 10))
    bars.set_title('C   Six random pixels on an 8 × 8 grid', loc='left', weight='bold')
    bars.legend(frameon=False)
    curves = fig.add_subplot(grid[1, 1])
    xs = list(range(55))
    costs = []
    for k, gs in sorted(frame.frontier().items()):
        values = [frame.total_fill(gs) + k*p for p in xs]
        curves.plot(xs, values, linewidth=1.5, linestyle='--', label=f'{k} region' + ('s' if k > 1 else ''))
        costs.append(values)
    curves.plot(xs, [min(y) for y in zip(*costs)], color=INK, lw=2.8, label='Optimum')
    curves.set(xlim=(0, 54), ylim=(0, 156), xlabel='Setup cost per region (pixel equivalents)',
               ylabel='Modeled redraw cost')
    curves.set_title('D   Optimal cost for the four-pixel case', loc='left', weight='bold')
    curves.legend(frameon=False, ncols=2, fontsize=8)
    fig.savefig(dest / 'damage-atlas.png', dpi=150, facecolor='white')
    plt.close(fig)


if __name__ == '__main__':
    main()

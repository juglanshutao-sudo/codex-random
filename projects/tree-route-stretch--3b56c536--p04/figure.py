"""Draw the replicate p95 distribution and worst witnessed local routes."""
import argparse
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.lines import Line2D
from matplotlib.ticker import MaxNLocator

from grid import build

COLORS = {'wilson': '#126980', 'bfs': '#ab5221'}
INK = '#1d2930'


def render(data, output):
    cfg = json.loads((data / 'config.json').read_text())
    report = json.loads((data / 'summary.json').read_text())
    with (data / 'trials.csv').open() as f:
        records = list(csv.DictReader(f))
    rows = len(cfg['cases'])
    fig = plt.figure(figsize=(10.4, 3.25 * rows + 1.3), facecolor='white')
    cells = fig.add_gridspec(rows, 2, width_ratios=[1.1, 1], left=.09, right=.96,
                             top=1 - .94 / fig.get_figheight(), bottom=.07, hspace=.49, wspace=.28)
    fig.suptitle('How far does a one-step trip go in a spanning tree?', x=.055, y=.975,
                 ha='left', fontsize=19, color=INK, fontweight='bold')
    fig.text(.057, .975 - .30 / fig.get_figheight(),
             'At each hop count, the curve shows the share of trees whose 95th-percentile edge trip fits within that count.',
             ha='left', va='top', fontsize=10, color='#405560')
    for i, spec in enumerate(cfg['cases']):
        name = spec['name']
        family = report[name]['families']
        ax = fig.add_subplot(cells[i, 0])
        tail_keys = [float(v) for f in family.values() for v in f['edge_p95_counts']]
        xmax = max(tail_keys)
        for method in ('bfs', 'wilson'):
            hist = sorted((float(v), n) for v, n in family[method]['edge_p95_counts'].items())
            x = [min(tail_keys) - 2]
            y = [0]
            for value, n in hist:
                x.append(value)
                y.append(y[-1] + n / cfg['trials'])
            x.append(xmax + 1)
            y.append(y[-1])
            ax.step(x, y, where='post', color=COLORS[method], lw=2.3)
            center = family[method]['median_edge_p95']
            ax.scatter([center], [.5], color=COLORS[method], edgecolors='white', s=52, zorder=3)
        ax.axhline(.5, color='#8999a2', lw=.75, ls=':', zorder=-1)
        ax.set_title(f'{name.capitalize()} lattice', loc='left', weight='bold', color=INK, fontsize=13)
        ax.set_xlabel('95th-percentile edge trip (hops)')
        ax.set_ylabel('Share of sampled trees')
        ax.set_xlim(min(tail_keys) - 2, xmax + 1)
        ax.set_ylim(-.03, 1.06)
        ax.set_yticks([0, .25, .5, .75, 1], ['0%', '25%', '50%', '75%', '100%'])
        ax.xaxis.set_major_locator(MaxNLocator(integer=True, nbins=7))
        ax.spines[['top', 'right']].set_visible(False)
        ax.spines[['bottom', 'left']].set_color('#adbac0')
        ax.tick_params(color='#adbac0', labelsize=9)
        ax.legend(handles=[Line2D([], [], color=COLORS[m], lw=2.4,
                                  label=f"{m.upper() if m == 'bfs' else 'Wilson'}  ·  median {family[m]['median_edge_p95']:g}")
                           for m in ('wilson', 'bfs')], loc='lower right', frameon=False, fontsize=9)
        map_ax = fig.add_subplot(cells[i, 1])
        method = max(family, key=lambda m: family[m]['worst_by_stretch']['edge']['stretch'])
        w = family[method]['worst_by_stretch']['edge']
        record = next(r for r in records if r['case'] == name and r['method'] == method
                      and int(r['rep']) == w['rep'])
        graph, _, edges, _ = build(spec)
        xy = {v: (v % spec['width'], v // spec['width']) for v in graph}
        mask = int(record['tree_mask'], 16)
        map_ax.add_collection(LineCollection([(xy[a], xy[b]) for j, (a, b) in enumerate(edges)
                                              if mask & (1 << j)], colors='#bcc9cb', linewidths=1))
        for route, color, style in ((w['tree_route_xy'], COLORS[method], '-'),
                                    (w['graph_route_xy'], '#a32554', '--')):
            x, y = zip(*route)
            map_ax.plot(x, y, color=color, lw=2.7, linestyle=style)
        ends = [w['tree_route_xy'][0], w['tree_route_xy'][-1]]
        map_ax.scatter(*zip(*ends), color='#a32554', edgecolors='white', s=34, zorder=4)
        map_ax.set_title(f"Longest sampled edge detour · {w['tree_distance']} hops", loc='center',
                         weight='bold', fontsize=12, color=INK)
        map_ax.set_xlabel(f"One-hop shortcut dashed   |   {method.capitalize()} tree {w['rep']}", fontsize=9)
        map_ax.set(xlim=(-.65, spec['width'] - .35), ylim=(spec['height'] - .35, -.65),
                   xticks=[], yticks=[], aspect='equal')
        map_ax.spines[:].set_visible(False)
    fig.savefig(output, dpi=145, facecolor=fig.get_facecolor())
    plt.close(fig)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('data', type=Path, help='study result directory')
    parser.add_argument('output', type=Path, help='PNG or PDF file')
    args = parser.parse_args()
    render(args.data, args.output)

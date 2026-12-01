"""Rebuild the publication figures from the stored individual results."""
import argparse
import csv
from itertools import groupby
from pathlib import Path
from statistics import mean
import matplotlib.pyplot as plt
from matplotlib.patches import Patch


def chart(root):
    colors = {'X': '#687a82', 'H': '#1c5d78', 'B': '#92354b', 'C': '#e09743'}
    fig, axes = plt.subplots(2, 1, figsize=(8, 4), sharex=True, layout='constrained')
    for ax, policy in zip(axes, ('fifo', 'easy')):
        with (root / 'reservation' / (policy + '.csv')).open() as f:
            for r in csv.DictReader(f):
                for slot in map(int, r['slots'].split()):
                    ax.broken_barh([(int(r['start']), int(r['duration']))], (slot - .43, .86), facecolors=colors[r['id']])
        ax.axvline(4, ls='--', lw=1, color='#202527')
        ax.set(title=policy.upper(), ylabel='Slot', yticks=range(4), xlim=(0, 25), ylim=(-.6, 3.6))
        ax.spines[['top', 'right']].set_visible(False)
    axes[-1].set_xlabel('Time (ticks)    ·    dashed line = H starts')
    axes[0].legend(handles=[Patch(color=c, label=k) for k, c in colors.items()], loc='upper right', ncol=4)
    fig.savefig(root / 'reservation.png', dpi=150)
    plt.close(fig)
    with (root / 'runs.csv').open() as f:
        data = list(csv.DictReader(f))
    fig, axes = plt.subplots(1, 3, figsize=(10, 4.3), sharey=True, layout='constrained')
    groups = [(k, list(rows)) for k, rows in groupby(data, lambda r: (r['load'], r['wide_share'], r['limit_factor']))]
    labels = [f'{k[0]} / {k[1]} / {k[2]}×' for k, _ in groups]
    for ax, (metric, label, scale) in zip(axes, [('util', 'Utilization (pp)', 100), ('narrow_p95', 'Narrow p95 wait (ticks)', 1), ('wide_p95', 'Wide p95 wait (ticks)', 1)]):
        for y, (_, rows) in enumerate(groups):
            diffs = [(float(r['easy_' + metric]) - float(r['fifo_' + metric])) * scale for r in rows if r['easy_' + metric] and r['fifo_' + metric]]
            if diffs:
                ax.hlines(y, min(diffs), max(diffs), color='#86a2a9', lw=2)
                ax.plot(mean(diffs), y, 'o', color='#0e5769', ms=5)
        ax.axvline(0, ls='--', lw=.8, color='#666666')
        ax.spines[['top', 'right']].set_visible(False)
        ax.set_xlabel(label)
    axes[0].set_yticks(range(len(groups)), labels)
    axes[0].set_ylabel('Target load / wide share / limit factor')
    axes[0].invert_yaxis()
    fig.suptitle('EASY minus FIFO  ·  mean and full range across paired seeds', fontsize=12)
    fig.savefig(root / 'width-effects.png', dpi=150)
    plt.close(fig)
    grid_path = root / 'follower-grid.csv'
    if grid_path.exists():
        with grid_path.open() as stream:
            rows = list(csv.DictReader(stream))
        cells = [[int(row['delta_horizon']) for row in rows if int(row['width']) == width]
                 for width in range(1, 5)]
        scale = max(abs(value) for line in cells for value in line)
        fig, ax = plt.subplots(figsize=(8.2, 2.7), layout='constrained')
        im = ax.imshow(cells, origin='lower', aspect='auto', interpolation='nearest',
                       cmap='RdBu_r', vmin=-scale, vmax=scale, extent=(.5, 40.5, .5, 4.5))
        ax.set(xlabel='Following job duration (ticks)', ylabel='Requested slots', yticks=range(1, 5),
               title='Change in drain time with EASY versus FIFO')
        fig.colorbar(im, ax=ax, label='EASY minus FIFO (ticks)')
        fig.savefig(root / 'follower-grid.png', dpi=150)
        plt.close(fig)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    chart(parser.parse_args().directory)

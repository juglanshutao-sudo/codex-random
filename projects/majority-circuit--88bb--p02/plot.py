"""Render the checked-in figure. Optional dependency matplotlib 3.10.8."""
import csv
from fractions import Fraction
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter


def main():
    destination = Path(__file__).parent / 'evidence'
    with (destination / 'census.csv').open() as f:
        rows = list(csv.DictReader(f))
    plt.rcParams.update({'font.size': 11, 'axes.spines.top': False, 'axes.spines.right': False})
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.1), layout='constrained', sharey=True)
    for ax, parity, title in zip(axes, (1, 0), ('Odd electorates', 'Even electorates')):
        for culture, color, marker in [('IC', '#244ba1', 'o'), ('IAC', '#ba570a', 's')]:
            filtered = [r for r in rows if r['culture'] == culture and int(r['n']) % 2 == parity]
            ax.plot([int(r['n']) for r in filtered], [float(Fraction(r['cycle_probability'])) for r in filtered],
                    label=culture, color=color, marker=marker, lw=2)
        ax.set(title=title, xlabel='Number of voters', xticks=range(1 if parity else 2, 16, 2))
        ax.grid(axis='y', color='#d7d7d7', lw=0.7)
        ax.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    axes[0].set_ylabel('Exact probability of a strict majority cycle')
    axes[0].legend(frameon=False, loc='lower right')
    fig.savefig(destination / 'cycle-rates.png', dpi=160)
    plt.close(fig)


if __name__ == '__main__':
    main()

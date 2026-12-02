"""Render the coverage of all cells from the published summary, without re-fitting."""
import csv
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm
import numpy as np


def render():
    here = Path(__file__).parent
    with (here/'results/summary.csv').open() as f:
        rows = list(csv.DictReader(f))
    fig, axes = plt.subplots(1, 2, figsize=(8.7, 5.9), sharey=True, layout='constrained')
    norm = TwoSlopeNorm(vmin=50, vcenter=95, vmax=100)
    for ax, metric, name in zip(axes, ['fieller_coverage', 'delta_coverage'], ['Fieller sets', 'Delta intervals']):
        z = np.array([float(r[metric])*100 for r in rows]).reshape(3, 9).T
        im = ax.imshow(z, cmap='RdBu', norm=norm, aspect='auto')
        ax.set_title(name, loc='left', weight='bold')
        ax.set_xticks(range(3), ['0.25', '2', '8'])
        ax.set_xlabel('Denominator signal (SE)')
        for row, col in np.ndindex(z.shape):
            shade = norm(z[row,col])
            ax.text(col, row, f'{z[row,col]:.1f}', ha='center', va='center',
                    color='white' if shade < .24 or shade > .78 else '#18232b')
        for divider in (2.5, 5.5):
            ax.axhline(divider, lw=2, color='white')
    axes[0].set_yticks(range(9), [f"{row['ratio']}    {float(row['corr']):+.1f}" for row in rows[:9]])
    axes[0].set_ylabel('True ratio     Correlation')
    cb = fig.colorbar(im, ax=axes, shrink=.83, ticks=[50,65,80,90,95,97.5,100])
    cb.set_label('Empirical coverage (%) · centered at 95')
    fig.suptitle('Coverage of nominal 95% ratio confidence sets', size=15, weight='bold')
    fig.savefig(here/'evidence/coverage.png', dpi=140)
    plt.close(fig)


if __name__ == '__main__':
    render()

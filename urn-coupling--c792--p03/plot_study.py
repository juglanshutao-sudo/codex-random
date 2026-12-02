"""Render the registered calibration plot (optional dependency: Matplotlib)."""
import argparse
from fractions import Fraction
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


def render(study, out):
    docs = json.loads((study / 'summary.json').read_text())
    n = json.loads((study / 'manifest.json').read_text())['draws']
    fig, axes = plt.subplots(1, 3, figsize=(10.4, 3.9), layout='constrained')
    for ax, case_id, title in zip(
        axes, ['high-overlap', 'middle-common', 'disjoint'],
        ['High overlap', 'Shared middle payoff', 'Disjoint labels']
    ):
        case = docs['cases'][case_id]
        for y, (method, m) in enumerate(case['methods'].items()):
            exact = float(Fraction(m['variance']))
            observed = n * m['observed_batch_variance']
            ax.plot([0, exact], [y, y], color='#b3c8d6', lw=3, zorder=1)
            ax.scatter(exact, y, s=42, color='#125278', zorder=2, label='Exact' if y == 0 else None)
            ax.scatter(observed, y + 0.12, s=29, color='#a04410', marker='x',
                       zorder=3, label='Estimated' if y == 0 else None)
        ax.set_title(title, loc='left', fontsize=12, weight='bold')
        ax.set(yticks=range(4), yticklabels=['Independent', 'Maximal', 'Label CDF', 'Payoff CDF'])
        ax.set_ylim(3.5, -0.5)
        ax.grid(axis='x', alpha=.22)
        ax.spines[['top','right','left']].set_visible(False)
        ax.tick_params(axis='y', length=0)
        ax.set_xlabel('Variance per pair')
    axes[0].legend(loc='lower right', frameon=False)
    fig.suptitle('Coupling changes the variance of a categorical payoff difference', fontsize=15, weight='bold')
    fig.savefig(out, dpi=155)
    plt.close(fig)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--study', type=Path, default=Path(__file__).parent/'evidence/registered')
    parser.add_argument('--out', type=Path, default=Path(__file__).parent/'evidence/variance.png')
    args = parser.parse_args()
    render(args.study, args.out)

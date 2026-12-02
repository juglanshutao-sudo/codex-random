"""Redraw the published figure. Requires matplotlib."""
import csv
import math
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import ScalarFormatter

HERE = Path(__file__).parent
STYLE = [('singleton', 'Singleton', '#087169', 'o'),
         ('empirical', 'Observed plug-in', '#50617a', 's'),
         ('uniform_model', 'Known-K uniform', '#ad561d', '^')]


def main():
    with (HERE / 'evidence/exact.csv').open(encoding='utf-8') as stream:
        rows = list(csv.DictReader(stream))
    fig, axes = plt.subplots(1, 2, figsize=(8.7, 4), layout='constrained', sharey=True)
    for ax, (family, label) in zip(axes, [('head80', 'One coupon holds 80% of mass'),
                                          ('zipf11', 'Zipf weights, exponent 1.1')]):
        for method, name, color, marker in STYLE:
            selected = [r for r in rows if r['family'] == family and r['method'] == method]
            n = [int(r['n']) for r in selected]
            rmse = [math.sqrt(float(r['mse'])) for r in selected]
            ax.plot(n, rmse, color=color, marker=marker, label=name, linewidth=1.8)
        ax.set_xscale('log')
        ax.set_yscale('log')
        ax.set_xticks([1, 8, 32, 128, 512])
        ax.xaxis.set_major_formatter(ScalarFormatter())
        ax.set_xlabel('Number of draws')
        ax.set_title(label, loc='left', fontsize=10.5)
        ax.grid(axis='y', color='#cccccc', linewidth=.6)
        ax.spines[['top', 'right']].set_visible(False)
    axes[0].set_ylabel('Root mean squared error')
    fig.suptitle('Missing-mass error across two 64-coupon catalogues', fontsize=13)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc='outside lower center', ncol=3, frameon=False)
    fig.savefig(HERE / 'evidence/risk.png', dpi=150, facecolor='white')


if __name__ == '__main__':
    main()

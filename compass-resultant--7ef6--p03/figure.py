"""Render the study's secondary grid. Optional dependency: matplotlib."""
import csv
import os
import tempfile
from pathlib import Path

os.environ.setdefault('MPLCONFIGDIR', str(Path(tempfile.gettempdir()) / 'atlas-P03-mpl'))
os.environ.setdefault('XDG_CACHE_HOME', str(Path(tempfile.gettempdir()) / 'atlas-P03-cache'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

root = Path(__file__).resolve().parent
with (root / 'evidence/v1/grid.csv').open() as stream:
    rows = list(csv.DictReader(stream))
fig, axes = plt.subplots(2, 1, figsize=(7.1, 5.8), sharex=True, layout='constrained')
for sigma, color, style in [(0, '#343637', ':'), (5, '#006ba4', '-'), (30, '#af4c00', '--'), (60, '#86528f', '-.')]:
    subset = [r for r in rows if int(r['sigma_deg']) == sigma]
    x = [int(r['zero_count']) / 60 for r in subset]
    axes[0].plot(x, [float(r['coverage']) for r in subset], color=color, ls=style, label=f'{sigma}°')
    axes[1].plot(x, [float(r['median_reported_error_deg'] or 'nan') for r in subset], color=color, ls=style)
axes[0].legend(title='Noise SD', ncols=4, loc='lower right', fontsize=9)
axes[0].set(ylabel='Batches reported', ylim=(-.03, 1.06))
axes[0].yaxis.set_major_formatter(PercentFormatter(1))
axes[1].set(ylabel='Median error when reported (°)', xlabel='Fraction of observations from the 0° component')
axes[1].xaxis.set_major_formatter(PercentFormatter(1))
for axis in axes:
    axis.grid(axis='y', alpha=.22)
    axis.spines[['right', 'top']].set_visible(False)
fig.suptitle('When does the 0.25 resultant threshold return a bearing?', fontsize=14)
fig.savefig(root / 'evidence/v1/coverage.png', dpi=160)

"""Render the two estimands from archived CSVs. Optional dependency: matplotlib 3.10.8."""
import csv
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

root = Path(__file__).resolve().parent

def records(path):
    with path.open() as handle:
        return list(csv.DictReader(handle))

main = [r for r in records(root/'main/summary.csv') if float(r['barrier']) == 1]
depth = records(root/'depth/continuity.csv')
fig, (prob, error) = plt.subplots(1, 2, figsize=(9, 3.8), constrained_layout=True)
grids = [int(r['intervals']) for r in main]
prob.axhline(float(main[0]['continuous_exact']), color='#242a30', linestyle=':', label='Continuous target')
for field, tag, color, marker in [('discrete','Grid observations','#29669a','s'),
                                   ('bridge','Bridge estimate','#ae4f27','o')]:
    prob.errorbar(grids, [float(r[field]) for r in main],
                  yerr=[4*float(r[field+'_se']) for r in main],
                  marker=marker, color=color, capsize=3, label=tag)
prob.set(title='Estimated hit probability, barrier 1', ylabel='Probability (bars show ±4 SE)')
prob.legend(loc='lower right', frameon=False, fontsize=8)
error.axhline(0, color='#242a30', linestyle=':')
for h, color, marker in [(0.05,'#177064','o'),(1,'#6a4c86','s')]:
    values = [float(r['shifted_minus_discrete']) for r in depth if float(r['barrier'])==h]
    error.plot(grids, values, marker=marker, color=color, label=f'Barrier {h:g}')
error.set(title='Error after shifting the barrier', ylabel='Shifted probability − discrete reference')
error.legend(loc='upper right', frameon=False, fontsize=8)
for ax in (prob,error):
    ax.set_xscale('log', base=4)
    ax.set_xticks(grids, [str(x) for x in grids])
    ax.set_xlabel('Monitoring dates')
    ax.grid(axis='y', alpha=.16)
    ax.spines[['top','right']].set_visible(False)
fig.savefig(root/'barrier.png', dpi=170)

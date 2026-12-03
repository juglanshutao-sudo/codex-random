"""Render measured chain means against the independently known closed form."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

root = Path(__file__).resolve().parents[1]
cases = json.loads((root/'evidence/scan.json').read_text())['cases']
rows = [r for r in cases if r['stiffness']==1 and r['friction']==2 and r['status']=='stable']
colors = {'BAOAB':'#006358', 'ABOBA':'#a34c25'}
markers = {'BAOAB':'o', 'ABOBA':'s'}
x = np.linspace(.01, 1.99, 500)
fig, axes = plt.subplots(1, 2, figsize=(8.7, 3.8), layout='constrained')
for i, (ax, label) in enumerate(zip(axes, ['Position  ·  ⟨q²⟩', 'Momentum  ·  ⟨p²⟩'])):
    ax.axhline(1, ls='--', lw=1, color='#313837', label='Gibbs baseline')
    for scheme in colors:
        series = [r for r in rows if r['scheme']==scheme]
        expected = np.ones(len(x)) if i == 0 else (1-x*x/4)**(1 if scheme=='BAOAB' else -1)
        ax.plot(x, expected, color=colors[scheme], lw=1, alpha=.7)
        y = np.array([r['sample_normalized_q2_p2_qp'][i] for r in series])
        ci = np.array([r['sample_ci95_normalized_q2_p2_qp'][i] for r in series])
        ax.errorbar([r['h_omega'] for r in series], y, yerr=[y-ci[:,0],ci[:,1]-y],
                    fmt=markers[scheme], ms=4.5, mfc='white', color=colors[scheme],
                    capsize=3, label=scheme, zorder=3)
    ax.set(title=label, xlabel='Reduced step   hω', xlim=(0,2.06))
    ax.spines[['top','right']].set_visible(False)
    ax.set_axisbelow(True)
    ax.grid(axis='y', color='#dde1df', lw=.7)
axes[0].set(ylabel='Second moment / Gibbs value', ylim=(.94,1.08))
axes[1].set_yscale('log')
axes[1].legend(frameon=False, fontsize=8, loc='upper left')
fig.suptitle('Full-step equilibrium at γ = 2,  m = k = kBT = 1', fontsize=13)
fig.supxlabel('Solid curves: closed form     •     Markers: chain means     •     Bars: independent-chain 95% t intervals',
               fontsize=9, color='#36433f')
fig.savefig(root/'evidence/moments.png', dpi=160)

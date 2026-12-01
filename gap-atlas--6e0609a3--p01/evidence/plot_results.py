"""Render default study effect sizes and near-zero denominator coverage."""
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

dest = Path(__file__).resolve().parent
summary = json.loads((dest/'default/summary.json').read_text())
families = ['oscillation', 'transition', 'kink', 'pulse']
fig, axes = plt.subplots(1, 2, figsize=(9.6, 4.5), sharey=True)
for ax, level in zip(axes, [0., .025]):
    ax.axvline(0, color='#4b5563', linewidth=.9)
    for pos, family in enumerate(families):
        for offset, pattern, color, marker in [(-.12, 'iid', '#1e6669','o'),
                                                 (.12, 'burst', '#ad4629','s')]:
            row = next(r for r in summary['groups']
                       if (r['family'],r['noise'],r['pattern']) == (family,level,pattern))
            gain = 100*row['median_gain']
            lo, hi = [100*v for v in row['gain_interval']]
            ax.errorbar(gain, pos+offset, xerr=[[gain-lo],[hi-gain]], fmt=marker,
                        markersize=5.2, color=color, capsize=3,
                        label=pattern if pos == 0 else None)
            if row['n_gain'] < row['n']:
                ax.annotate(str(row['n_gain'])+'/128', (gain,pos+offset),
                            xytext=(0,-10 if offset>0 else 8),textcoords='offset points',
                            ha='center',fontsize=7,color=color)
    ax.set_title('Clean observations' if level == 0 else 'Noise SD = 2.5% of latent range')
    ax.set_xlim(-100,100)
    ax.set_xticks([-100,-50,0,50,100])
    ax.set_ylim(3.55,-.62)
    ax.grid(axis='x', color='#dce2e3', linewidth=.6)
    for side in ('right','top','left'):
        ax.spines[side].set_visible(False)
axes[0].set_yticks(range(4), ['Oscillation','Transition','Kink','Pulse'])
axes[1].legend(frameon=False, loc='upper right', fontsize=9)
fig.suptitle('PCHIP gain over linear interpolation', x=.12, ha='left',
             fontweight='bold',fontsize=16)
fig.supxlabel('Median paired reduction in held-out RMSE (%)', y=.13,fontsize=10)
fig.text(.12,.025,'Bars show 95% percentile bootstrap intervals. Counts mark groups with undefined ratios in some trials.',
         fontsize=8, color='#48525c')
fig.subplots_adjust(left=.14,right=.97,top=.79,bottom=.26,wspace=.1)
fig.savefig(dest/'effects.png', dpi=155)

# Fresh follow-up replicates, with the whole paired noise trajectory resampled per draw.
sweep = json.loads((dest/'noise-sweep/summary.json').read_text())
fig, ax = plt.subplots(figsize=(8.3, 4.4))
for pattern, color, marker in [('iid','#1e6669','o'), ('burst','#ad4629','s')]:
    points = sweep['patterns'][pattern]['points']
    x = [100*p['noise'] for p in points]
    y = [100*p['median_gain'] for p in points]
    low = [100*p['gain_interval'][0] for p in points]
    high = [100*p['gain_interval'][1] for p in points]
    ax.fill_between(x, low, high, color=color, alpha=.14)
    ax.plot(x, y, color=color, marker=marker, markersize=3.5, linewidth=1.5, label=pattern)
ax.axhline(0, color='#50555a', linewidth=.9)
ax.set_xticks([0,.3,.6,1,1.5,2,3,4,5])
ax.set_xlim(-.04, 5.04)
ax.set_xlabel('Noise standard deviation (% of latent signal range)')
ax.set_ylabel('Median paired RMSE reduction (%)')
ax.set_title('Oscillatory signals under increasing observation noise',loc='left',fontweight='bold',pad=10)
ax.legend(frameon=False)
ax.spines[['top','right']].set_visible(False)
ax.grid(axis='y', alpha=.18)
fig.subplots_adjust(left=.13,right=.97,top=.86,bottom=.24)
fig.text(.13,.035,'192 fresh trials. Shading shows pointwise 95% bootstrap intervals. Markers give tested levels.',
         fontsize=8, color='#48525c')
fig.savefig(dest/'noise-effects.png', dpi=155)

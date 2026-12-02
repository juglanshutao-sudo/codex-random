"""Render the empirical result as a static, publication-ready PNG."""
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from engine import GaussianHMM, infer
from records import observations

ROOT = Path(__file__).resolve().parent
study = ROOT/'evidence/study'
model = GaussianHMM(**json.loads((study/'steel-fit.json').read_text())['hmm'])
series = observations(ROOT/'examples/steel-holdout.csv')
day = '2018-01-19'
ticks, values = series[day]
hours = np.array(ticks)/4
_, post, _ = infer(model,values)
summary = json.loads((ROOT/'evidence/v3/summary.json').read_text())

fig, axes = plt.subplots(3,1,figsize=(8.3,6.6),gridspec_kw={'height_ratios':[2,1,1.45]},layout='constrained')
a,b,c = axes
colors = ['#10547e','#efac4d','#842b46']
a.plot(hours,values,color='#313539',lw=1.25)
a.scatter(hours,values,c=[colors[i] for i in post.argmax(axis=1)],s=15,zorder=3)
a.set_title('Steel plant meter  /  19 Jan 2018',loc='left',fontweight='bold')
a.set_ylabel('Energy per 15 min (kWh)')
for idx,(label,color) in enumerate(zip(['S0','S1','S2'],colors)):
    a.scatter([],[],c=color,s=20,label=label)
a.legend(ncols=3,frameon=False,loc='upper left')
cmax=post.max(axis=1)
b.plot(hours,cmax,color='#10547e',lw=1.4)
b.scatter(hours[cmax<.8],cmax[cmax<.8],color='#842b46',s=15,zorder=3)
b.axhline(.8,color='#666',ls='--',lw=.8)
b.set_ylabel('Max posterior')
b.set_ylim(.4,1.05)
b.set_xlabel('Clock hour')
for ax in [a,b]:
    ax.set_xlim(0,24)
    ax.set_xticks(range(0,25,4))
for y,(condition,label) in enumerate([('shifted','+6 A offset'),('iid','Independent states'),('persistent','Persistent states')]):
    row=summary[condition]
    val=100*row['map_minus_gmm']
    lo,hi=np.array(row['paired_percentile_interval'])*100
    c.errorbar(val,y,xerr=[[val-lo],[hi-val]],fmt='o',color=colors[0] if val>0 else colors[2],capsize=3)
c.set_yticks([0,1,2],labels=['+6 A offset','Independent states','Persistent states'])
c.set_ylim(-.6,2.65)
c.axvline(0,color='#888',lw=.9)
c.set_title('Synthetic shifts  /  12 paired test sequences per condition',loc='left',fontweight='bold')
c.set_xlabel('Marginal MAP minus GMM accuracy (percentage points; 95% shift bootstrap)')
for ax in axes:
    ax.spines[['top','right']].set_visible(False)
    ax.grid(axis='y',alpha=.15)
fig.savefig(ROOT/'evidence/holdouts.png',dpi=150,bbox_inches='tight')

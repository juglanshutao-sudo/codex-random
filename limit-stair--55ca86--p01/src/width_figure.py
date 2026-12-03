"""Paired coverage and finite width from the V3 published summary."""
import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('summary',type=Path)
parser.add_argument('output',type=Path)
args=parser.parse_args()
with args.summary.open() as file:
    table={(r['law'],r['mode'],r['n'],r['method']):r for r in csv.DictReader(file)}
cases=[('lognormal','independent2','100'),('lognormal','informative2','100'),('uniform','rare01','100')]
labels=['Independent limits','Concentration-linked limits','1% sensitive assignments']
methods=[('all_rank','All reports · rank','#135e50','o'),('low_arm_rank','Preassigned arm · rank','#c26c21','^'),
         ('v1_greenwood','V1 Greenwood','#863f68','s'),('complete_rank_oracle','Complete values · rank','#465479','D')]
metrics=['joint_issue_cover','finite_width_mean','finite_width_n']
fig,axes=plt.subplots(1,3,figsize=(11.8,3.3),layout='constrained',sharey=True)
for ax,metric,title in zip(axes,metrics,['Issued and covering','Mean width when finite','Finite-width fraction']):
    for offset,(m,name,color,mark) in zip(np.linspace(-.21,.21,len(methods)),methods):
        values=[]
        for case in cases:
            r=table[(*case,m)]
            value=float(r[metric])
            values.append(value/int(r['reps']) if metric=='finite_width_n' else value)
        ax.scatter(values,np.arange(len(cases))+offset,s=42,label=name,c=color,marker=mark)
    ax.set_title(title,fontsize=11)
    ax.grid(axis='x',alpha=.25)
    ax.set_ylim(2.48,-.5)
    if metric!='finite_width_mean':
        ax.set_xlim(-.05,1.06)
        ax.set_xticks([0,.25,.5,.75,1])
    if metric=='joint_issue_cover':
        ax.axvline(.95,color='#888',ls=':',lw=1)
axes[0].set_yticks(range(3),labels)
fig.legend(*axes[0].get_legend_handles_labels(),loc='outside lower center',ncols=4,fontsize=9,frameon=False)
fig.savefig(args.output,dpi=160)

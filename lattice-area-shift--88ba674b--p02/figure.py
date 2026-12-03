"""Plot variance ratios and hit-count distributions from one archived standard study."""
import argparse
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.ticker import FuncFormatter

from area import study_cases, summarize
from run import load_run


def plot(folder, output):
    groups = load_run(folder)
    if [c for c,_ in groups] != study_cases():
        raise ValueError('figure requires the six standard study cases')
    fig, (ratios, counts) = plt.subplots(1, 2, figsize=(11.4, 5.4),
                                         gridspec_kw={'width_ratios':[1.18,1]})
    fig.subplots_adjust(left=.12, right=.97, top=.74, bottom=.19, wspace=.36)
    fig.patch.set_facecolor('#fcfbf7')
    for ax in (ratios, counts):
        ax.set_facecolor('#fcfbf7')
        ax.spines[['top','right','left']].set_visible(False)
        ax.tick_params(axis='both', length=0, pad=6)
    teal, ochre = '#076960', '#b76519'
    fig.text(.045,.914,'Turning a thin strip changes grid precision',size=21,weight='bold')
    repeats = len(groups[0][1]['lattice'])
    fig.text(.046,.854,f'Equal point budgets   /   {repeats:,} independent translations or draws per method and condition',
             size=11,color='#405354')
    ratios.set_title('Variance relative to IID', loc='left', fontsize=13, weight='bold', pad=12)
    ratios.axvline(1,color='#78827c',lw=1,ls='--')
    labels = []
    for i, (case, samples) in enumerate(groups):
        labels.append(f"{case.m}  /  " + (f'strip {case.angle:g}°' if case.shape=='rect' else 'disk'))
        for row, color, marker, delta in zip(summarize(case,samples)[1:],(teal,ochre),('o','s'),(-.11,.11)):
            ratio = row['ratio']
            if ratio is None or ratio <= 0:
                ratios.text(.02, i+delta, 'undefined' if ratio is None else '0',
                            transform=ratios.get_yaxis_transform(), color=color, fontsize=8)
                continue
            lo, hi = row['lower95'], row['upper95']
            ratios.plot(ratio, i+delta, color=color, marker=marker, ms=5)
            if lo is not None and hi is not None and lo > 0:
                ratios.hlines(i+delta, lo, hi, color=color, lw=1.6)
                ratios.plot([lo, hi], [i+delta]*2, '|', color=color, ms=6)
    ratios.set(yticks=range(6),yticklabels=labels,xscale='log',xlabel='Sample variance / IID sample variance')
    ratios.invert_yaxis()
    ratios.set_xticks([.03,.1,.3,1,3,10],labels=['.03','.1','.3','1','3','10'])
    ratios.grid(axis='x', alpha=.18)
    handles = [Line2D([],[],color=c,marker=m,linestyle='',label=l) for c,m,l in
               [(teal,'o','Shared shift'),(ochre,'s','Independent per cell')]]
    ratios.legend(handles=handles,loc='upper left',bbox_to_anchor=(0,-.17),ncol=2,frameon=False,fontsize=9)
    counts.set_title('Hits per shifted grid · m = 16',loc='left',fontsize=13,weight='bold',pad=12)
    for i, offset, color, label in [(0,-.18,teal,'Strip at 0°'),(1,.18,'#6a75a8','Strip at 30°')]:
        vals=groups[i][1]['lattice']
        freq=np.bincount(vals,minlength=9)/len(vals)
        counts.bar(np.arange(len(freq))+offset,freq,.36,color=color,label=label)
    counts.set(xlabel='Number of points inside strip (out of 256)',ylabel='Share of trials',
               xticks=range(9),ylim=(0,1))
    counts.yaxis.set_major_formatter(FuncFormatter(lambda x,_: f'{x:.0%}'))
    counts.grid(axis='y',alpha=.18)
    counts.legend(loc='upper center',ncol=2,frameon=False,fontsize=9)
    fig.text(.046,.026,'Whiskers: approximate 95% Monte Carlo intervals. Disk radius = 0.18. Strip size = 1/2 × 1/(4m).',size=9,color='#405354')
    fig.savefig(output,dpi=155)
    plt.close(fig)


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder',type=Path)
    p.add_argument('output',type=Path)
    args=p.parse_args()
    try:
        plot(args.folder,args.output)
    except (ValueError, OSError, KeyError) as exc:
        p.exit(2, f'error: {exc}\n')

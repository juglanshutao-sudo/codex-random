"""Plot per-start outcomes for the four matched transfer conditions."""
import argparse
import csv
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch
from chart import chinese_font
from diagnostics import GROUPS

def render(folder, target):
    chinese_font()
    with (folder/'trials.csv').open() as f:
        trials=list(csv.DictReader(f))
    entries=[('SARSA',11,'学习 · 11'),('SARSA',29,'学习 · 29'),('SARSA',47,'学习 · 47'),
             ('momentum',11,'顺速度'),('zero-feedback',11,'零奖励')]
    fig,axes=plt.subplots(4,1,figsize=(9.8,7.7),layout='constrained',sharex=True)
    fig.suptitle('同一起点在四种山谷里能否到顶？',fontsize=19,ha='left',x=.13)
    palette=['#e0a58a','#215a61']
    for ax,condition,label in zip(axes,GROUPS,['标准','只加陡','只加阻力','加陡并加阻力']):
        matrix=[]
        for policy,seed,_ in entries:
            rows=sorted((r for r in trials if r['policy']==policy and int(r['seed'])==seed and
                        r['condition']==condition),key=lambda r:int(r['trial']))
            matrix.append([int(r['goal']=='True') for r in rows])
        ax.imshow(matrix,cmap=ListedColormap(palette),vmin=0,vmax=1,interpolation='nearest',aspect='auto')
        ax.set_yticks(range(len(entries)),[v[2] for v in entries])
        ax.set_xticks([-.5+i for i in range(25)],minor=True)
        ax.set_yticks([-.5+i for i in range(6)],minor=True)
        ax.grid(which='minor',color='white',linewidth=.7)
        ax.tick_params(which='both',length=0)
        for i,row in enumerate(matrix):
            ax.text(24.05,i,f'{sum(row)}/24',ha='left',va='center',fontsize=9)
        ax.set_xlim(-.5,26)
        ax.set_title(label,loc='left',fontsize=12)
        ax.spines[:].set_visible(False)
    axes[0].legend(handles=[Patch(color=palette[1],label='到顶'),Patch(color=palette[0],label='200 步截断')],
                   loc='lower right',bbox_to_anchor=(1,1),ncols=2,frameon=False,fontsize=9)
    ticks=(0,5,11,17,23)
    axes[-1].set_xticks(ticks,[f'{-.6+(i+.5)*.2/24:.3f}' for i in ticks])
    axes[-1].set_xlabel('由左到右为 24 个固定起点（初速度为零），同一列始终代表同一起点')
    fig.savefig(target,dpi=135)
    plt.close(fig)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder',type=Path)
    p.add_argument('target',type=Path)
    args=p.parse_args()
    render(args.folder,args.target)

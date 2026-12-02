"""Study figure from the actual fixed-matrix CSV/JSON, including cost penalties."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from wrench_fixture.render import style,BG,INK,MUTED,TEAL,OCHRE,GRID


def main():
    records=json.loads((ROOT/'v3/evidence/study.json').read_text())['records']
    lookup={(r['case'],r['budget'],r['method']):r for r in records}
    style();plt.rcParams['svg.hashsalt']='wrench-v3-study-1'
    fig=plt.figure(figsize=(14,6))
    fig.text(.045,.93,'ACCURACY / COMPUTATIONAL COST',fontsize=23,weight='bold')
    fig.text(.045,.866,'Same LP-query budget cap · independent complete small-fixture oracle · all outcomes retained',fontsize=11,color=MUTED)
    ax=fig.add_axes([.065,.22,.53,.48]);names=['opposed_zero','opposed_torque','rectangle','bench','thin_rotated'];x=np.arange(len(names));width=.24
    fixed=[lookup[n,8,'V1 fixed angles']['worst_missing_distance_n'] for n in names]
    adaptive=[lookup[n,8,'V3 adaptive']['worst_missing_distance_n'] for n in names]
    bounds=[lookup[n,8,'V3 adaptive']['certified_distance_n'] for n in names]
    for offset,values,color,name in [(-width,fixed,MUTED,'V1 actual missing distance'),(0,adaptive,TEAL,'V3 actual missing distance'),(width,bounds,OCHRE,'V3 proven distance upper')]:
        ax.bar(x+offset,values,width*.9,color=color,label=name)
        for xx,value in zip(x+offset,values):ax.text(xx,value+.65,f'{value:.2g}',ha='center',va='bottom',fontsize=8,color=color)
    ax.set_xticks(x,['Jaws / 0','Jaws / 0.8','Rectangle','Four contacts','Thin rotated'],fontsize=9)
    ax.set_ylabel('worst force-space distance [N]');ax.set_ylim(0,max(fixed+bounds)*1.24);ax.grid(axis='y',color=GRID,alpha=.6)
    ax.set_title('01   Accuracy at an 8-query cap',loc='left',fontsize=13,pad=15)
    ax.legend(frameon=False,fontsize=8.5,loc='upper left')
    bx=fig.add_axes([.705,.22,.25,.48]);budgets=[8,16,32]
    for method,color,name in [('V1 fixed angles',MUTED,'V1 fixed'),('V3 adaptive',TEAL,'V3 exact + adaptive')]:
        values=[lookup['bench',b,method]['seconds']*1000 for b in budgets]
        bx.plot(budgets,values,'o-',color=color,label=name,linewidth=2)
        if method=='V3 adaptive':
            for b,y in zip(budgets,values):bx.annotate(str(lookup['bench',b,method]['actual_lp_calls'])+' calls',(b,y),xytext=(0,9),textcoords='offset points',ha='center',fontsize=8,color=color)
    bx.set_title('02   Four-contact construction cost',loc='left',fontsize=12,pad=15)
    bx.set_xlabel('LP-query budget cap');bx.set_ylabel('observed wall time [ms]');bx.set_xticks(budgets);bx.grid(color=GRID,alpha=.6);bx.set_ylim(bottom=0)
    bx.legend(frameon=False,fontsize=8.5,loc='upper left')
    fig.text(.065,.1,'A complete inner polygon can still lack a tight outer certificate at a small budget. V3 reports that target as unmet.',fontsize=10,color=MUTED)
    fig.text(.065,.061,'Timing is one observed run on this host; construction includes exact arithmetic. Independent replay cost is recorded separately in study.csv.',fontsize=9,color=MUTED)
    out=ROOT/'v3/demo';out.mkdir(exist_ok=True)
    fig.savefig(out/'study-comparison.svg',metadata={'Date':None},facecolor=BG)
    fig.savefig(out/'study-comparison.png',dpi=160,facecolor=BG);plt.close(fig)


if __name__=='__main__':main()

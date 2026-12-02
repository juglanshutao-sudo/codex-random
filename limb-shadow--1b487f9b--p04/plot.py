"""Rebuild the paper figure from the measured CSV files. Requires matplotlib, numpy."""
import argparse
import csv
from pathlib import Path
from math import sqrt
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Circle

plt.rcParams.update({'font.family':'sans-serif',
                     'font.sans-serif':['Noto Sans CJK JP','Microsoft YaHei','DejaVu Sans'],
                     'axes.unicode_minus':False,'font.size':10,'axes.spines.top':False,
                     'axes.spines.right':False,'axes.labelcolor':'#344956',
                     'xtick.color':'#54646a','ytick.color':'#54646a'})
TEAL, RED, GOLD, INK = '#067879','#ba4b43','#b58223','#18323a'


def read_rows(folder,name):
    with (folder/name).open(encoding='utf-8') as f:
        return list(csv.DictReader(f))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dir',type=Path,default=Path('results'))
    folder=parser.parse_args().dir
    sweep,curves,conv=[read_rows(folder,n+'.csv') for n in ('sweep','curves','convergence')]

    fig,axes=plt.subplots(2,2,figsize=(11.5,8.5),gridspec_kw={'width_ratios':[.92,1.3]})
    fig.subplots_adjust(left=.085,right=.965,top=.83,bottom=.105,hspace=.62,wspace=.32)
    fig.patch.set_facecolor('#faf9f5')
    for ax in axes.flat:
        ax.set_facecolor('#faf9f5')
    fig.text(.085,.95,'星缘与半径',fontsize=26,weight='bold',color=INK)
    fig.text(.087,.899,'同一颗行星沿不同轨迹过境。恒星中央更亮，临边更暗。',fontsize=12,color='#475b60')
    ax=axes[0,0]
    g=np.linspace(-1.05,1.05,460)
    xx,yy=np.meshgrid(g,g)
    rr=xx*xx+yy*yy
    intens=np.ma.masked_where(rr>1,.4+.6*np.sqrt(np.maximum(0,1-rr)))
    ax.imshow(intens,extent=[-1.05,1.05,-1.05,1.05],origin='lower',cmap='YlOrBr_r',vmin=.18,vmax=1.13)
    ax.add_patch(Circle((0,0),1,fill=False,color='#956d42',lw=.9))
    for b,c in [(0,TEAL),(.97,RED)]:
        ax.plot([-1.2,1.2],[b,b],c=c,lw=1.2)
        ax.add_patch(Circle((0,b),.08,color=INK,zorder=3))
        ax.text(1.23,b,f'b = {b:g}',va='center',color=c,fontsize=9)
    ax.set(xlim=(-1.23,1.88),ylim=(-1.06,1.12),aspect='equal')
    ax.axis('off')
    ax.set_title('星面亮度与两条过境弦',loc='left',color=INK,weight='bold')
    ax=axes[0,1]
    for b,c in [(0.,TEAL),(.97,RED)]:
        row=[r for r in curves if float(r['b'])==b]
        x=[float(r['x']) for r in row]
        ax.plot(x,[100*float(r['flux_limb']) for r in row],label=f'b = {b:g}',color=c,lw=2.3)
        ax.plot(x,[100*float(r['flux_uniform']) for r in row],color=c,ls='--',lw=1.05)
    ax.set(xlabel='沿弦位移 x / 恒星半径',ylabel='相对通量（%）',xlim=(-1.15,1.15))
    ax.set_title('光变剖面  /  实线 u = 0.6，虚线 u = 0',loc='left',color=INK,weight='bold')
    ax.legend(loc='lower right',frameon=False,ncol=2)
    ax=axes[1,0]
    for u,c in [(0.,'#899390'),(.3,GOLD),(.6,TEAL),(.9,RED)]:
        row=[r for r in sweep if float(r['k'])==.08 and float(r['u'])==u and r['bias_pct'] and float(r['b'])<=1.07]
        ax.plot([float(r['b']) for r in row],[float(r['bias_pct']) for r in row],label=f'{u:g}',color=c,lw=2)
    ax.axvline(.92,color='#666666',lw=.8,ls=':')
    ax.set(xlabel='冲击参数 b',ylabel='半径偏差（%）',xlim=(0,1.08))
    ax.set_title('均匀盘反演  /  k = 0.08',loc='left',color=INK,weight='bold')
    ax.legend(title='临边系数 u',ncol=4,fontsize=8,loc='lower left',frameon=False,columnspacing=.7)
    ax=axes[1,1]
    counts=[16,32,64,128,256]
    err=[max(abs(float(r['ring_minus_strip_ppm'])) for r in conv if int(r['n'])==n) for n in counts]
    ax.semilogy(counts,err,color=TEAL,lw=2,marker='o',ms=5)
    ax.axhline(.05,color=RED,ls='--',lw=.9)
    ax.text(250,.072,'预设阈值 0.05 ppm',ha='right',color=RED,fontsize=9)
    ax.set(xlabel='每个径向分段的 Simpson 区间数',ylabel='最大深度绝对差（ppm）',xticks=counts)
    ax.set_title('独立校验  /  八种几何与亮度条件',loc='left',color=INK,weight='bold')
    for ax in [axes[0,1],axes[1,0],axes[1,1]]:
        ax.grid(axis='y',color='#c8cfcb',linewidth=.6,alpha=.7)
        ax.set_axisbelow(True)
    fig.text(.087,.028,'固定冲击参数，取瞬时中点深度。左下点线标记内切 b = 1 − k。右下比较环带积分与独立纵条积分。',fontsize=9,color='#56666a')
    fig.savefig(folder/'experiment.png',dpi=144,facecolor=fig.get_facecolor())
    plt.close(fig)

if __name__=='__main__':
    main()

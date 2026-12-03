"""Rebuild the paper figure from the measured CSV files. Requires matplotlib, numpy."""
import argparse
import csv
from pathlib import Path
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


def plot_applicability(folder):
    summary = read_rows(folder,'small_summary.csv')
    precision = read_rows(folder,'precision.csv')
    fig,axes = plt.subplots(1,2,figsize=(12.4,5.5),gridspec_kw={'width_ratios':[1.05,1.]})
    fig.subplots_adjust(left=.083,right=.975,top=.74,bottom=.20,wspace=.37)
    fig.patch.set_facecolor('#faf9f5')
    fig.text(.083,.925,'什么时候能把行星近似为一点？',fontsize=23,weight='bold',color=INK)
    fig.text(.085,.845,'左图检验已知亮度律的局部近似。右图检验均匀盘反演能从给定深度分辨出哪些半径。',fontsize=11,color='#475b60')
    for ax in axes:
        ax.set_facecolor('#faf9f5')
        ax.grid(axis='y',color='#c8cfcb',linewidth=.6,alpha=.65)
        ax.set_axisbelow(True)
    ax=axes[0]
    for u,c in [(.3,GOLD),(.6,TEAL),(.9,RED)]:
        group=[r for r in summary if float(r['u'])==u]
        ax.plot([float(r['k']) for r in group],[-float(r['worst_bias_pct']) for r in group],
                color=c,marker='o',ms=4,label=f'u = {u:g}')
    ax.axhline(.5,color=INK,ls='--',lw=1)
    ax.text(.31,.58,'0.5% 目标',ha='right',color=INK,fontsize=9)
    ax.set(xlabel='真实行星半径比 k',ylabel='51 条弦中最大的半径低估（%）',xlim=(0,.33),ylim=(0,3.8))
    ax.set_title('有限遮挡面积的代价',loc='left',weight='bold',color=INK)
    ax.legend(frameon=False,loc='upper left',ncol=1,fontsize=9)
    ax=axes[1]
    chords=[.97,1.05,1.075,1.079,1.08]
    for i,b in enumerate(chords):
        for half,offset,c,marker in [(0,.13,INK,'o'),(20,-.13,RED,'|')]:
            r=next(r for r in precision if float(r['b'])==b and float(r['half_ppm'])==half)
            lo,hi=float(r['allowed_k_low']),float(r['allowed_k_high'])
            ax.plot([lo,hi],[i+offset]*2,color=c,lw=2,marker=marker,ms=5,
                    label=f'±{half} ppm' if i==0 else None)
    ax.set(yticks=range(len(chords)),yticklabels=[str(b) for b in chords],
           xlabel='均匀星盘模型的相容半径比',ylabel='冲击参数 b',xlim=(-.002,.102),ylim=(4.5,-.55))
    ax.set_title('允许测量误差后，半径可以落在哪里',loc='left',weight='bold',color=INK)
    ax.legend(frameon=False,loc='upper left',ncol=2,fontsize=9)
    fig.text(.086,.052,'左图每组覆盖 0 ≤ b ≤ 1 − k；右图固定 k = 0.08、u = 0.6。外切 b = 1.08 时，零误差也允许一整段半径。',fontsize=9,color='#56666a')
    fig.savefig(folder/'applicability.png',dpi=144,facecolor=fig.get_facecolor())
    plt.close(fig)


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
    plot_applicability(folder)

if __name__=='__main__':
    main()

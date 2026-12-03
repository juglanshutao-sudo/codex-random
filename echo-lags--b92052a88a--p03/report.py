"""Scientific figures for the study and observed series."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

from model import center_scale

INK='#213144'
TEAL='#06756b'
OCHRE='#ac6023'
MUTED='#5b6b7b'
PAPER='#faf9f5'
COLORS={'raw':OCHRE,'fitted':TEAL,'oracle':'#615880'}


def style(ax):
    ax.set_facecolor(PAPER)
    ax.spines[['top','right','left']].set_visible(False)
    ax.spines['bottom'].set_color('#bac5c8')
    ax.tick_params(colors=MUTED,length=0,pad=6)
    ax.grid(axis='y',color='#dfe3df',linewidth=.8)
    ax.set_axisbelow(True)


def base(rows,height):
    fig,axes = plt.subplots(rows,1,figsize=(9,height),facecolor=PAPER)
    for ax in axes:
        style(ax)
    return fig,axes


def finish(fig,path):
    fig.savefig(path,dpi=150,bbox_inches='tight',facecolor=PAPER)
    plt.close(fig)


def study_plot(all_summaries,first_curves,path):
    c = all_summaries[0]['condition']
    fig,(ax,bx) = base(2,7.9)
    fig.subplots_adjust(hspace=.58,top=.85,bottom=.11,left=.13,right=.97)
    fig.text(.13,.955,'Can two response delays be separated?',fontsize=22,
             fontweight='bold',color=INK)
    fig.text(.13,.903,f"First condition: {c['name']}  ·  ρ = {c['rho']:g}  ·  N = {c['n']}  ·  target delays {c['lag1']}, {c['lag2']}",
             fontsize=10,color=MUTED)
    ax.set_title('One paired trial',loc='left',fontsize=13,color=INK,fontweight='bold')
    for delay in (c['lag1'],c['lag2']):
        ax.axvline(delay,color='#a1aaa6',ls=':',lw=1)
    for method,vals in first_curves:
        marker = {'raw':'o','oracle':'','fitted':'D'}[method]
        ax.plot(np.arange(len(vals)),vals,marker=marker,markersize=3.5,
                color=COLORS[method],label=method,ls='--' if method=='oracle' else '-',
                lw=1.8,alpha=.9)
    ax.axhline(0,color=MUTED,lw=.8)
    ax.set_xlabel('Input leads response by k sampling intervals')
    ax.set_ylabel('Pearson CCF')
    ax.legend(frameon=False,loc='best',ncol=3,fontsize=9)
    bx.set_title('Exact recovery across independently generated records',loc='left',
                 fontsize=13,fontweight='bold',color=INK)
    for j,m in enumerate(('raw','oracle','fitted')):
        vals = [s['results'][m] for s in all_summaries]
        rates = np.array([100*v['recovery'] for v in vals])
        lows,highs = np.array([v['ci95'] for v in vals]).T*100
        bx.errorbar(np.arange(len(vals))+(j-1)*.16,rates,
                    yerr=[np.maximum(rates-lows,0),np.maximum(highs-rates,0)],capsize=3,
                    color=COLORS[m],fmt=['o','s','D'][j],label=m)
    bx.set_xticks(np.arange(len(all_summaries)),[s['condition']['name'] for s in all_summaries])
    bx.set_xlim(-.5,len(all_summaries)-.5)
    bx.set_ylim(-4,104)
    bx.set_ylabel('Both delays recovered (%)')
    fig.text(.13,.025,'Points show the fraction of paired trials recovering both delays. Bars show 95% Wilson intervals.',
             fontsize=9,color=MUTED)
    finish(fig,path)


def filter_caption(diagnostic):
    test = diagnostic['ljung_box']['fitted']
    label = f"Q({diagnostic['lags']}) = {test['q']:.3f}, df = {test['df']}"
    if test['p_approx'] is None:
        return f"{label}, p unavailable ({test['unavailable_reason']})"
    return f"{label}, approx. p = {test['p_approx']:.4g}"


def observed_plot(x,y,profiles,L,diagnostic,acf,path):
    fig,(ax,bx,cx) = base(3,9.4)
    fig.subplots_adjust(hspace=.80,top=.86,left=.13,right=.96)
    fig.text(.13,.938,'Observed delay profile',fontsize=22,fontweight='bold',color=INK)
    fig.text(.13,.878,f'{len(x)} ordered pairs  ·  {len(x)-L-1} common response times per lag',
             fontsize=10,color=MUTED)
    for v,label,color in [(x,'input x',OCHRE),(y,'response y',TEAL)]:
        scaled=center_scale(v)
        ax.plot(scaled/scaled.std(),color=color,label=label,lw=1.4)
    ax.set_ylabel('Standard deviations')
    ax.set_xlabel('Observation index')
    ax.legend(frameon=False,ncol=2)
    for m,curve in profiles.items():
        bx.plot(np.arange(len(curve)),curve,color=COLORS[m],label=m,marker='o',ms=4)
    bx.axhline(0,color=MUTED,lw=.8)
    bx.legend(frameon=False)
    bx.set_ylabel('Pearson CCF')
    bx.set_xlabel('Input leads response by k sampling intervals')
    k = np.arange(1,diagnostic['lags']+1)
    cx.bar(k-.17,acf['raw'],width=.34,color=OCHRE,label='raw input')
    cx.bar(k+.17,acf['fitted'],width=.34,color=TEAL,label='input residual')
    cx.axhline(0,color=MUTED,lw=.8)
    cx.set_xticks(k)
    cx.set_ylabel('Input ACF')
    cx.set_xlabel('Separation in sampling intervals')
    cx.set_title('Input filter check  ·  '+filter_caption(diagnostic),loc='left',fontsize=11,color=INK)
    cx.legend(frameon=False,ncol=2,fontsize=9)
    finish(fig,path)

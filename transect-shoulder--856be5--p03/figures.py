"""Figures generated from real survey and replicate arrays."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

GREEN = '#006e66'
RUST = '#ab4831'


def axes(rows=1, cols=2, size=(10,4)):
    plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,
                         'figure.facecolor':'white','savefig.facecolor':'white'})
    return plt.subplots(rows,cols,figsize=size,layout='constrained')


def survey_figure(out, survey, x, y, hit, result, curve):
    fig,(a,b) = axes()
    a.scatter(x[~hit],y[~hit],s=8,c='#aebbc3',label='Missed')
    a.scatter(x[hit],y[hit],s=10,c=GREEN,label='Detected')
    a.axhline(0,color='#2f3840',lw=1)
    a.set(xlabel='Along transect (km)',ylabel='Signed perpendicular distance (m)',
          xlim=(0,survey.length),ylim=(-survey.width,survey.width),title='One simulated survey')
    a.legend(loc='upper right',framealpha=.94)
    d = [r['distance_m'] for r in curve]
    b.plot(d,[r['truth_p'] for r in curve],c=RUST,label='Generating probability',lw=2)
    if result['esw_m'] is not None:
        b.plot(d,[r['cdc_assuming_g0_one'] for r in curve],c=GREEN,lw=2,
               label='Fitted with g(0) fixed at 1')
    b.set(xlabel='Absolute perpendicular distance (m)',ylabel='Detection probability',
          title=f"{result['n']} observations  /  {len(y)} animals",ylim=(-.02,1.06))
    b.legend(frameon=False)
    fig.savefig(out/'survey.png',dpi=140)
    plt.close(fig)


def study_figure(out,rows):
    fig, panes = axes(size=(11,4.6))
    levels = [(50,1),(50,.65),(130,1),(130,.65)]
    for a,L in zip(panes,(1,80)):
        for idx,(sigma,g0) in enumerate(levels):
            subset = [r for r in rows if (r['length_km'],r['sigma_true_m'],r['g0'])==(L,sigma,g0)]
            for off,method,color,label in [(-.11,'strip_per_km2',RUST,'Fixed strip'),
                                           (.11,'corrected_per_km2',GREEN,'Distance fit')]:
                vals = [r[method] for r in subset if r[method] is not None]
                lo,med,hi = np.quantile(vals,[.1,.5,.9])
                a.errorbar(idx+off,med,yerr=[[med-lo],[hi-med]],fmt='o',color=color,
                           capsize=4,label=label if idx==0 else None)
        a.axhline(30,color='#3a4250',lw=.9,ls='--',label='True density')
        a.set_xticks(range(4),[f'{s} / {g:.2f}' for s,g in levels])
        a.set(xlabel='Scale (m) / center detection probability',ylabel='Density (individuals/km²)',
              title=f'{L} km effort',ylim=(0,None))
        a.grid(axis='y',alpha=.15)
    panes[1].legend(frameon=False,loc='best',fontsize=8)
    fig.suptitle('Across simulated surveys: median and central 80% of estimates',fontsize=13)
    fig.savefig(out/'density.png',dpi=140)
    plt.close(fig)

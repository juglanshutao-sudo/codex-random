"""生成四种观测方式的设计研究图。仅此脚本需要 matplotlib。"""
import csv
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from duct import DEFAULT, evaluate

with open('evidence/conditions.csv') as source:
    rows=[r for r in csv.DictReader(source) if r['method']=='geometric' and r['area_pct']=='0']
fig,axes=plt.subplots(2,2,figsize=(10,6),layout='constrained',facecolor='#faf9f2')
ink,orange='#166449','#a9512a'
r=evaluate(DEFAULT)
s=r['series']['geometric']
ax=axes[0,0]
for m,cl,style in [('geometric',ink,'-'),('arithmetic',orange,'--'),('direct','#565e80',':')]:
    ax.plot(r['x'],r['series'][m]['r'],style,color=cl,label=m)
ax.axvspan(s['band']['low'],s['band']['high'],color=ink,alpha=.1)
ax.axhline(.05,lw=1,color='#777',ls=':')
ax.legend(fontsize=8,frameon=False)
ax.set(title='A   Frequency response',xlabel='Frequency / design frequency',ylabel='Reflected power fraction')
ax=axes[0,1]
lengths=[-10,-5,0,5,10]
ratios=[2,4,9,16]
matrix=[[float(next(r['width'] for r in rows if int(r['ratio'])==a and int(r['length_pct'])==l)) for a in ratios] for l in lengths]
im=ax.imshow(matrix,aspect='auto',vmin=0,cmap='YlGn')
ax.set(xticks=range(4),xticklabels=ratios,yticks=range(5),yticklabels=lengths,title='B   Tolerance map',xlabel='Outlet / inlet area',ylabel='Length error (%)')
fig.colorbar(im,ax=ax,label='Bandwidth / design frequency')
ax=axes[1,0]
for i,a in enumerate(ratios):
    d=next(d for d in rows if int(d['ratio'])==a and int(d['length_pct'])==0)
    ax.plot([float(d['low']),float(d['high'])],[i,i],lw=9,color=ink,solid_capstyle='butt')
ax.set(xlim=(.1,1.9),yticks=range(4),yticklabels=ratios,xlabel='Frequency / design frequency',ylabel='Outlet / inlet area',title='C   Passband intervals')
ax.axvline(1,color='#777',lw=1,ls=':')
ax=axes[1,1]
for a in ratios:
    rr=[r for r in rows if int(r['ratio'])==a]
    ax.plot(lengths,[100*float(d['design_r']) for d in rr],marker='o',label=str(a))
ax.axhline(5,color='#777',ls=':')
ax.set(xlabel='Length error (%)',ylabel='Reflected power at design point (%)',title='D   Design-point sensitivity')
ax.legend(title='Area ratio',fontsize=7,ncol=2,frameon=False)
for ax in axes.flat:
    ax.set_facecolor('#faf9f2')
    ax.spines[['right','top']].set_visible(False)
    ax.title.set_fontsize(12)
fig.savefig('evidence/design-study.png',dpi=115)

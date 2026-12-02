"""Optional publication figure from a dataset and its actual match rows."""
import argparse
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from trail import digest, read, trace_by_id


def plot(data, report, outfile):
    if digest(data['network'])!=report['network_hash']:
        raise ValueError('network differs from match')
    trace=trace_by_id(data,report['trace'])
    if digest([[p['x'],p['y']] for p in trace['points']])!=report['trace_hash']:
        raise ValueError('trace differs from match')
    rows=report['points']
    fig,(ax,margins)=plt.subplots(2,1,figsize=(10,6),layout='constrained',
                                  gridspec_kw={'height_ratios':[2.4,1]})
    fig.suptitle(f"Trail review  /  {report['trace']}",fontsize=17,fontweight='bold',ha='left',x=.065)
    for edge,(u,v) in data['network']['edges'].items():
        a,b=data['network']['nodes'][u],data['network']['nodes'][v]
        ax.plot([a[0],b[0]],[a[1],b[1]],c='#b0ada7',lw=3,zorder=0)
        if edge in ('lower0','upper0','spur'):
            ax.text((a[0]+b[0])/2,(a[1]+b[1])/2+1.5,edge,fontsize=9,color='#575451')
    for r in rows:
        a,b=r['xy_m'],r['snap_m']
        ax.plot([a[0],b[0]],[a[1],b[1]],c='#c3b1a6',lw=.9)
    observed=list(zip(*(r['xy_m'] for r in rows)))
    snapped=list(zip(*(r['snap_m'] for r in rows)))
    ax.scatter(*observed,c='#d6603e',marker='o',s=16,label='Observation',zorder=3)
    ax.scatter(*snapped,c='#087c75',marker='s',s=13,label='Viterbi projection',zorder=4)
    for r in rows:
        if r['ambiguous']:
            ax.annotate(str(r['index']),r['xy_m'],xytext=(0,8),textcoords='offset points',ha='center',fontsize=8)
    ax.legend(loc='upper left',frameon=False,ncols=2)
    ax.set(aspect='equal',ylabel='North (m)',xlabel='East (m)')
    margins.axhspan(0,1.098612, color='#ffefd9',label='Within 3:1 of another path')
    margins.plot([r['index'] for r in rows],[r['margin_nats'] for r in rows],marker='.',color='#087c75')
    margins.set(ylabel='Path margin (nats)',xlabel='Observation index')
    margins.legend(loc='upper right',frameon=False,fontsize=8)
    for a in [ax,margins]:
        a.spines[['top','right']].set_visible(False)
    with Path(outfile).open('xb') as f:
        fig.savefig(f,format='png',dpi=140)
    plt.close(fig)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    for key in ('data','match','out'):
        cli.add_argument(key)
    a=cli.parse_args()
    plot(read(a.data),read(a.match),a.out)

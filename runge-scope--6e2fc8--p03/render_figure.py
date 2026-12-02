"""Render the published two-panel figure from the saved experiment tables."""
import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


def render(folder, out):
    with (folder/'clean.csv').open() as f:
        clean = [r for r in csv.DictReader(f) if r['function']=='runge']
    with (folder/'witness.csv').open() as f:
        witness = list(csv.DictReader(f))
    fig, axes = plt.subplots(1, 2, figsize=(9,4.25), layout='constrained')
    colors = {'fh3':'#007c72','polynomial':'#a94723','linear':'#445a78'}
    labels = {'fh3':'FH (d=3)','polynomial':'Global polynomial','linear':'Piecewise linear'}
    for ax, table, metric, title in zip(axes,(clean,witness),('edge_max','edge_lambda'),
            ('Runge function: maximum error','Worst-case noise amplification')):
        for method, color in colors.items():
            for layout, style in [('uniform','-'),('lobatto','--')]:
                data = sorted((int(r['n']),float(r[metric])) for r in table
                              if r['method']==method and r['layout']==layout)
                if not data:
                    continue
                x,y = zip(*data)
                ax.plot(x,y,style,marker='o' if layout=='uniform' else 's',ms=3,
                        color=color,linewidth=1.8,label=labels[method] if layout=='uniform' else None)
        ax.set(yscale='log',xlabel='Number of nodes',title=title,xticks=[9,17,33,41])
        ax.grid(True,axis='y',alpha=.2)
        ax.spines[['top','right']].set_visible(False)
    axes[0].set_ylabel('Maximum absolute error')
    axes[1].set_ylabel('Edge grid operator norm')
    axes[0].legend(fontsize=8,loc='upper left',frameon=False)
    fig.suptitle('Edge reconstruction on |x| ≥ 0.8\nSolid circles: equispaced     Dashed squares: Chebyshev–Lobatto',fontsize=12)
    fig.savefig(out,dpi=160)
    plt.close(fig)


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder',type=Path)
    p.add_argument('output',type=Path)
    a = p.parse_args()
    render(a.folder,a.output)

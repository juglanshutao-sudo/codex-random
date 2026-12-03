"""Generate the static research plate from replayable station and trial tables."""
import argparse
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from fold import read_sites


def table(path):
    with path.open() as stream:
        return list(csv.DictReader(stream))


def draw(root, target):
    plt.rcParams.update({'font.size': 10, 'axes.spines.top': False, 'axes.spines.right': False,
                         'axes.labelcolor': '#183443', 'text.color': '#183443',
                         'axes.titleweight': 'bold', 'axes.titlelocation': 'left'})
    teal, rust, navy = '#007f81', '#bf542e', '#193e5a'
    fig = plt.figure(figsize=(11.4, 7.2), layout='constrained', facecolor='#fbfaf7')
    gs = fig.add_gridspec(2, 2, width_ratios=[1.65, 1], height_ratios=[1, 1])
    ax, hist = fig.add_subplot(gs[0, 0]), fig.add_subplot(gs[1, 0])
    net, weak = fig.add_subplot(gs[0, 1]), fig.add_subplot(gs[1, 1])
    for a in [ax, hist, net, weak]:
        a.set_facecolor('#fbfaf7')
    for key, color, label in [('post', rust, '0% planted'), ('partial', teal, '65% planted'),
                              ('pre', navy, '100% planted')]:
        curve = table(root/key/'curve.csv')
        x = [int(r['unfold_pct']) for r in curve]
        y = [float(r['tau1']) for r in curve]
        ax.plot(x, y, label=label, c=color, lw=2)
        j = np.argmax(y)
        ax.scatter(x[j], y[j], color=color, s=24, zorder=3)
    ax.set(title='A   Concentration through unfolding', xlabel='Unfolding (%)',
           ylabel='Largest eigenvalue τ₁', xlim=(-20,120), ylim=(.47,1.04))
    ax.legend(frameon=False, fontsize=9)
    sites = read_sites(root/'partial'/'sites.csv')
    theta = np.linspace(0, 2*np.pi, 250)
    net.plot(np.cos(theta), np.sin(theta), c='#82949a', lw=.8)
    for g, color, label in [(0, rust, 'Observed'), (.65, teal, '65% corrected')]:
        obs = sites.adjusted(g)
        # Equal-area radius from nearest pole; hollow symbols denote the upper hemisphere.
        n, e, d = obs.T
        for lower in [True, False]:
            mask = (d>=0)==lower
            scale = np.sqrt(1+np.abs(d[mask]))
            net.scatter(e[mask]/scale, n[mask]/scale, s=13,
                        label=label if lower else None, facecolors=color if lower else 'none',
                        edgecolors=color, alpha=.85)
    net.text(0,1.05,'N',ha='center')
    net.text(1.05,0,'E',va='center')
    net.set(title='B   24 directions on an equal-area net', aspect='equal',
            xlim=(-1.2,1.4), ylim=(-1.08,1.26))
    net.legend(loc='upper center', bbox_to_anchor=(.53, -.015), ncol=2,
               frameon=False, fontsize=8, handlelength=.8, columnspacing=1.2)
    net.axis('off')
    boots = table(root/'partial'/'bootstrap.csv')
    peaks = [int(r['peak_pct']) for r in boots if r['peak_pct']]
    hist.hist(peaks, bins=np.arange(min(peaks)-.5,max(peaks)+1.5), color=teal)
    interval = json.loads((root/'partial'/'summary.json').read_text())['percentile95']
    for bound in interval:
        hist.axvline(bound, color=rust, ls='--', lw=1.5)
    hist.set(title=f'C   Whole-site bootstrap (n = {len(boots)})',
             xlabel='Best unfolding (%)', ylabel='Resamples')
    hist.text(.025,.94,f'95% percentile interval\n{interval[0]:.2f}–{interval[1]:.2f}%',
              transform=hist.transAxes, va='top')
    for key, color, label in [('near_axis', navy, 'Axis 2° from strike'),('uniform', rust,'Identical bedding')]:
        curve = table(root/key/'curve.csv')
        tau = np.array([float(r['tau1']) for r in curve])
        weak.plot(x,(tau.max()-tau)*1e4,label=label, color=color, lw=2)
    weak.axhspan(0,2.5, color=teal, alpha=.12, label='Near-peak tolerance')
    weak.set(title='D   Geometries with little leverage', xlabel='Unfolding (%)',
             ylabel='Loss from maximum (×10⁻⁴)', xlim=(-20,120))
    weak.legend(frameon=False, fontsize=8)
    fig.suptitle('Fold compass   /   Finding a common magnetic axis', fontsize=20, weight='bold')
    fig.savefig(target,dpi=155)
    plt.close(fig)


def draw_compound(root, target):
    summary = json.loads((root/'compound'/'results.json').read_text())
    example = json.loads((root/'compound'/'opposite30'/'summary.json').read_text())
    fig, (ax, side) = plt.subplots(1, 2, figsize=(10.8, 4.3),
                                   gridspec_kw={'width_ratios':[1.5,1]}, layout='constrained')
    teal, rust = '#007f81', '#bf542e'
    for mode, color, label in [('common', teal, 'Both limbs rotate together'),
                                ('opposite', rust, 'Limbs rotate oppositely')]:
        groups = [r for r in summary if r['mode']==mode and r['resolved']==100]
        angles = [r['yaw_at_strike0_deg'] for r in groups]
        medians = [r['median_peak_pct'] for r in groups]
        limits = np.array([r['resolved_range_pct'] for r in groups]).T
        ax.fill_between(angles, *limits, color=color, alpha=.15)
        ax.plot(angles, medians, 'o-', color=color, lw=2, ms=4, label=label)
    partial = next(r for r in summary if r['mode']=='opposite' and r['yaw_at_strike0_deg']==-30)
    censored = next(r for r in summary if r['mode']=='opposite' and r['yaw_at_strike0_deg']==-45)
    point = (partial['yaw_at_strike0_deg'], partial['median_peak_pct'])
    ax.annotate(f"{partial['statuses'].get('edge',0)} / {partial['trials']} at scan edge",
                xy=point, xytext=(-10,123), ha='center', fontsize=8,
                arrowprops={'arrowstyle':'->','color':rust})
    ax.scatter(*point, s=35, facecolors='none', edgecolors=rust)
    ax.text(-45,57,f"−45°: {censored['statuses'].get('edge',0)} / {censored['trials']}\nat scan edge",
            fontsize=8,ha='left')
    ax.set(title='A   Same magnetization age in every trial',
           xlabel='Vertical rotation of the 0°-strike limb (degrees)',
           ylabel='Best unfolding (%)', xlim=(-49,49),ylim=(49,128))
    ax.legend(frameon=False, fontsize=8, loc='lower center')
    for key, label, color in [('pre','Simple fold',teal),('compound/opposite30','Opposite 30° rotations',rust)]:
        curve = table(root/key/'curve.csv')
        x = np.array([int(v['unfold_pct']) for v in curve])
        y = np.array([float(v['tau1']) for v in curve])
        side.plot(x,y,c=color,label=label,lw=2)
        j = y.argmax()
        side.scatter(x[j],y[j],c=color,s=22)
    low, high = example['percentile95']
    side.axvspan(low,high,color=rust,alpha=.12)
    side.axvline(100,ls=':',color='#456274')
    side.set(title='B   Paired 24-site example', xlabel='Unfolding (%)',
             ylabel='Largest eigenvalue τ₁',xlim=(-20,120),ylim=(.46,1.03))
    side.legend(frameon=False,fontsize=8,loc='lower right')
    fig.suptitle('Structural rotation shifts a resolved peak', fontweight='bold',fontsize=17)
    fig.savefig(target,dpi=155)
    plt.close(fig)


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('evidence', type=Path)
    p.add_argument('output', type=Path)
    p.add_argument('--compound-output', type=Path)
    args = p.parse_args()
    draw(args.evidence, args.output)
    if args.compound_output:
        draw_compound(args.evidence, args.compound_output)

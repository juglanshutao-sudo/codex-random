"""Render per-batch points and instrument-error bands from hydrometer.py output."""
import argparse
import csv
from datetime import datetime
from itertools import groupby
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.dates as dates
import matplotlib.pyplot as plt


def plot(curves, dest):
    with curves.open(encoding='utf-8', newline='') as stream:
        rows = sorted(csv.DictReader(stream), key=lambda r:(r['batch'], r['timestamp_utc']))
    groups = [(name,list(group)) for name,group in groupby(rows,lambda r:r['batch'])]
    if not groups:
        raise ValueError('no measured batches')
    fig,axes = plt.subplots(len(groups),1,squeeze=False,figsize=(8,2.2+2.0*len(groups)))
    for (name,group), ax in zip(groups,axes[:,0]):
        times = [datetime.fromisoformat(r['timestamp_utc'].replace('Z','+00:00')) for r in group]
        ax.fill_between(times,*[[float(r[k]) for r in group] for k in ['sg_low','sg_high']],
                        color='#98c8ca',alpha=.65,label='Instrument range')
        ax.plot(times,[float(r['sg']) for r in group],'.-',color='#075e61',lw=1.5,ms=8,label='Corrected SG')
        refs = [(t,r) for t,r in zip(times,group) if r['hydro_sg']]
        if refs:
            ref_times = [t for t, _ in refs]
            values = [float(r['hydro_sg']) for _, r in refs]
            errors = None
            if all(r.get('hydro_low') and r.get('hydro_high') for _, r in refs):
                errors = [[v - float(r['hydro_low']) for v, (_, r) in zip(values, refs)],
                          [float(r['hydro_high']) - v for v, (_, r) in zip(values, refs)]]
            ax.errorbar(ref_times, values, yerr=errors, fmt='x', color='#bb542d',
                        capsize=3, zorder=3, label='Hydrometer')
        ax.set_title(name,loc='left',weight='bold')
        ax.set_ylabel('Specific gravity')
        locator = dates.AutoDateLocator(minticks=3, maxticks=6)
        ax.xaxis.set_major_locator(locator)
        ax.xaxis.set_major_formatter(dates.ConciseDateFormatter(locator))
        ax.set_xlabel('UTC')
        ax.ticklabel_format(axis='y',useOffset=False)
        ax.spines[['top','right']].set_visible(False)
        ax.grid(axis='y',alpha=.20)
    handles = {}
    for ax in axes[:, 0]:
        artists, labels = ax.get_legend_handles_labels()
        handles.update(zip(labels, artists))
    fig.legend(handles.values(), handles.keys(), loc='upper center', ncol=3, frameon=False)

    fig.tight_layout(pad=1.6, rect=(0, 0, 1, 0.94))
    fig.savefig(dest,dpi=130)
    plt.close(fig)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('curves',type=Path)
    p.add_argument('dest',type=Path)
    args=p.parse_args()
    plot(args.curves,args.dest)

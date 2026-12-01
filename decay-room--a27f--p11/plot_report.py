"""Plot an exported JSON report and CSV curve. Requires Matplotlib."""
import argparse
import csv
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('json', type=Path)
    p.add_argument('csv', type=Path)
    p.add_argument('output', type=Path)
    p.add_argument('--title', default='Broadband impulse-response decay')
    args = p.parse_args()
    report = json.loads(args.json.read_text())
    with args.csv.open() as stream:
        values = [(float(row['elapsed_s']), float(row['edc_db'])) for row in csv.DictReader(stream)
                  if row['edc_db']]
    fig, (ax, windows) = plt.subplots(2, 1, sharex=True, figsize=(9.5,5.5), height_ratios=(3,1))
    if values:
        x, y = np.array(values).T
        ax.plot(x,y, color='#293546', lw=1.5)
    rate = report['sample_rate_hz']
    for start, end, color, text in [
        (report['preceding_window_start_relative_frame'],report['noise_tail_start_relative_frame'],
         '#e3ded1','Preceding window'),
        (report['noise_tail_start_relative_frame'],report['observed_frames'],'#e5eace','Tail window')]:
        ax.axvspan(start/rate,end/rate,color=color,label=text,zorder=0)
    for index, (name,fit) in enumerate(report['fits'].items()):
        accepted = fit['status'] == 'accepted'
        color = '#007674' if accepted else '#a24338'
        label = f"{name}  {fit['seconds']:.3f} s" if accepted else name+'  rejected'
        windows.text(.993,index,label,va='center',ha='right',
                     transform=windows.get_yaxis_transform(),color=color)
        if 'start_s' in fit:
            a,b = fit['start_s'],fit['end_s']
            windows.plot([a,b],[index]*2,lw=5,color=color,solid_capstyle='butt')
            if accepted:
                ax.plot([a,b],[fit['slope_db_s']*t+fit['intercept_db'] for t in (a,b)],
                        color='#007674',ls='--',lw=1.2)
    ax.set_ylim(-65,3)
    ax.set_ylabel('Energy relative to start (dB)')
    ax.set_title(args.title,loc='left',weight='bold')
    ax.legend(loc='upper right',fontsize=8)
    windows.set_yticks([0,1,2],list(report['fits']))
    windows.set_ylim(2.6,-.6)
    windows.set_xlabel('Time from selected start (s)')
    windows.set_xlim(0, report['duration_s'])
    for panel in (ax, windows):
        panel.spines[['top','right']].set_visible(False)
        panel.grid(axis='x',alpha=.2)
    fig.tight_layout()
    fig.savefig(args.output,dpi=150)
    plt.close(fig)


if __name__ == '__main__':
    main()

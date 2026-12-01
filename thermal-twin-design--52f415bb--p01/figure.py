"""Draw a publication-style SVG from saved results, independently of simulation."""
import argparse,csv,json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


def draw(directory):
    design=json.loads((directory/'design.json').read_text())
    with (directory/'summary.csv').open() as file: rows=list(csv.DictReader(file))
    cases=list(dict.fromkeys(r['case'] for r in rows)); colors=['#64748b','#b45522','#126e63']
    with plt.rc_context({'svg.fonttype':'none','svg.hashsalt':'thermal-twin-design','font.size':9,'axes.spines.right':False,'axes.spines.top':False}):
        fig,(a,b)=plt.subplots(1,2,figsize=(9.2,3.8),width_ratios=[.85,1.5], layout='constrained')
        for i,(key,col) in enumerate(zip(['uniform','log','fisher'],colors)):
            t=design['seconds'][key];a.scatter(t,[i]*len(t),c=col,s=26,alpha=.85)
            vals=[float(next(r['recovered'] for r in rows if r['method']==key and r['case']==name)) for name in cases]
            b.plot(vals,np.arange(len(cases))+(i-1)*.17,'o',label=key,c=col,ms=5)
        a.set_xscale('log');a.set_yticks(range(3),['uniform','log','Fisher']);a.set_ylim(-.55,2.55)
        a.set_xlabel('Time since step (s, log scale)');a.set_title('Sampling schedules',loc='left',weight='bold')
        b.set_yticks(np.arange(len(cases)),cases);b.invert_yaxis();b.set_xlim(-.04,1.04);b.set_xlabel('Fraction recovering both time constants within 1.25×');b.set_title('Finite-noise recovery',loc='left',weight='bold');b.grid(axis='x',alpha=.2);b.legend(loc='lower center',bbox_to_anchor=(.5,-.37),ncol=3,frameon=False)
        fig.savefig(directory/'experiment.svg',metadata={'Date':None});plt.close(fig)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('directory',type=Path);draw(p.parse_args().directory)

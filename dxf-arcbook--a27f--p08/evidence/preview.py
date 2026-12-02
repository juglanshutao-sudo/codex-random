"""Plot the four delivered contours from the current Arcbook ledger (optional matplotlib)."""
import math
from pathlib import Path
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(HERE))
from arcbook import report

def trace(segment):
    start = segment['start_ocs']
    if segment['kind'] != 'arc':
        return [start,segment['end_ocs']]
    cx,cy = segment['center_ocs']
    radius = segment['radius']
    t0 = math.atan2(start[1]-cy,start[0]-cx)
    angles = [t0+segment['sweep_radians']*j/160 for j in range(161)]
    return [(cx+radius*math.cos(t),cy+radius*math.sin(t)) for t in angles]

def main():
    data = report((HERE/'examples/workshop.dxf').read_bytes())
    fig,axes = plt.subplots(2,2,figsize=(9,6),layout='constrained')
    fig.suptitle('DXF Arcbook   /   Workshop contours', fontsize=17, ha='left', x=.04)
    for panel, entity in zip(axes.flat,data['entities']):
        for s in entity['segments']:
            pts = trace(s)
            xs,ys = zip(*pts)
            color = '#126057' if s['kind']=='arc' else '#303e49'
            panel.plot(xs,ys,color=color,lw=2.3,zorder=3)
            panel.scatter(*s['start_ocs'],s=13,color='#303e49',zorder=4)
            if s['center_ocs']:
                panel.scatter(*s['center_ocs'],marker='+',color='#c05129',s=36,zorder=4)
        panel.set_title(f"{entity['handle']}   {entity['layer']}",loc='left',fontsize=11,fontweight='bold')
        area = f"{entity['signed_area']:.3f} mm²" if entity['closed'] else 'open'
        panel.set_xlabel(f"L = {entity['length']:.3f} mm     A = {area}",fontsize=9)
        panel.set_aspect('equal', adjustable='datalim')
        panel.grid(color='#e0e4e7',linewidth=.6)
        panel.margins(.17)
        panel.tick_params(labelsize=8,length=0)
        for spine in panel.spines.values():
            spine.set_color('#d9e1e3')
    fig.savefig(HERE/'evidence/workshop.png',dpi=150,facecolor='white')
    plt.close(fig)

if __name__ == '__main__':
    main()

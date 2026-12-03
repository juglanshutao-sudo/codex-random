"""Generate the original contour plate from a continuous height field."""
import math
from pathlib import Path
import numpy as np
from matplotlib.figure import Figure
x,y=np.meshgrid(np.linspace(0,880,280),np.linspace(0,392,135))
z=0.22*x-0.27*y+26*np.sin((x+y)/91)+44*np.sin((y-.25*x)/76)
for cx,cy,h,sx,sy in [(330,30,120,118,45),(565,350,136,137,60),(740,50,95,102,62),(60,230,90,73,82),(385,150,-73,122,52)]:
    z+=h*np.exp(-((x-cx)/sx)**2/2-((y-cy)/sy)**2/2)
cs=Figure().subplots().contour(x,y,z,levels=np.arange(-84,345,5))
out=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 392" preserveAspectRatio="none"><rect width="880" height="392" fill="#eae9d7"/>']
for i,segs in enumerate(cs.allsegs):
    for pts in segs:
        if len(pts)<3: continue
        d='M'+' L'.join('%.1f %.1f'%tuple(p) for p in pts[::2])
        out.append(f'<path d="{d}" fill="none" stroke="{("#b3b69b" if i%4 else "#8e987e")}" stroke-width="{(.7 if i%4 else 1.05)}"/>')
out.append('</svg>')
Path(__file__).with_name('terrain.svg').write_text(''.join(out))

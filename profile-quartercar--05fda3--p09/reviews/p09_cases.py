import json,csv,sys
from pathlib import Path
import numpy as np
from roadiri import analyze

def sim(rs,dx=.25,init=11,width=4,step=.25):
 p=Path('probe.csv')
 with p.open('w') as f:
  w=csv.writer(f);w.writerow(['distance','left','right']);w.writerows((x,z,z) for x,z in rs)
 cfg=dict(distance_unit='m',elevation_unit='m',sample_step_m=dx,init_m=init,segment_edges_m=[rs[0][0],rs[-1][0]],window_m=width,window_step_m=step)
 Path('probe.json').write_text(json.dumps(cfg));return analyze('probe.json',[p])
for n in (2,3,5,10):
 rs=[(j*25+i*.25, round(.003*np.sin(i*.41),10)) for j in range(n) for i in range(81)]
 r,(x,t,_,_)=sim(rs)
 idx=r['short_windows']['paired']['peak']['from_m'];print('runs',n,'peak',idx,'mod',idx%25,'max raw same',all(np.array_equal(t[:80],t[81*j:81*j+80]) for j in range(n)))
rs=[(0,0),(.05,.001),(.1,.002)];r,_=sim(rs,.05,.075,.05,.05);print('short.valid-init',r['runs'],r['unavailable'])

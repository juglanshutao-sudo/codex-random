"""Measure V1 fixed vs adaptive integration and ordinal cloud seams."""
from datetime import date,timedelta
from pathlib import Path
import sys
from types import SimpleNamespace
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import emulsion as e

a=SimpleNamespace(lat=.8,lon=0,facing=180,fov=300,top=90,weather='clear',seed=71)
d=date(2025,3,21)
mask=e.landscape(1200,768,90,'flat')
dense,_=e.collect(a,d,1,mask,step=.5/60,adaptive=False)
hit=dense[:37]>1e-10
print('method,top37_pixels,dense_pixels_recovered,total_minutes,dense_recall')
for name,adaptive,step in [('V1-fixed-20s',False,1/3),('V2-adaptive',True,1/3),('reference-.5s',False,.5/60)]:
    raw,_=e.collect(a,d,1,mask,step=step,adaptive=adaptive)
    observed=raw[:37]>1e-10
    print(f'{name},{observed.sum()},{(observed&hit).sum()},{raw.sum():.6f},{(observed&hit).sum()/hit.sum():.6f}')
print('weather,junctions,jump_over_.25,jump_over_.75,max_jump')
for name in ['V1-day-reset','V2-shared-anchors']:
    jumps=[]
    for i in range(35):
        left=date(2025,5,20)+timedelta(days=i)
        pair=[]
        for day,minute in [(left,1440-1/6),(left+timedelta(days=1),1/6)]:
            t=np.array([minute])
            arr=e.daily_cloud(day.toordinal(),192,t) if name.startswith('V1') else e.transmission(day,192,t,'seeded')
            pair.append(arr[0])
        jumps.append(abs(pair[0]-pair[1]))
    print(f'{name},35,{sum(x>.25 for x in jumps)},{sum(x>.75 for x in jumps)},{max(jumps):.8f}')

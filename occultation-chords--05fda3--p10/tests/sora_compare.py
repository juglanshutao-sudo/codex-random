"""Independent checks against published pre-clock-shift SORA contacts and its exposure sampling."""
from pathlib import Path
import csv
import json
import math
import sys
import itertools

import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from chords import load_event, assess, utc, point

base=Path(__file__).resolve().parents[1]/'examples'
raw=json.loads((base/'chariklo.json').read_text())
axes,stations,epoch=load_event(raw)
sizes=[]
with (base/'sora-contacts.csv').open() as source:
    for row in csv.DictReader(source):
        st=next(s for s in stations if s['id']==row['station'])
        for label,timestamp in zip(('ingress','egress'),st['raw']):
            loc=point(st,(utc(timestamp)-epoch).total_seconds())
            ref=[float(row[f'{label}_{axis}']) for axis in ('f','g')]
            distance=math.dist(loc,ref)
            sizes.append(distance)
            print(f"{row['station']} {label} df={loc[0]-ref[0]:+.3f} dg={loc[1]-ref[1]:+.3f} km")
print(f"held-out endpoints={len(sizes)} max={max(sizes):.3f} km rms={math.sqrt(sum(x*x for x in sizes)/len(sizes)):.3f} km")
assert len(sizes)==10 and max(sizes)<4.3

hakos=stations[-1]
# SORA step='exposure': shared 0.1 s grid from first midpoint to last midpoint,
# strict interior of each individual exposure. Same supplied local trajectory.
frames=np.array(hakos['frames'])
time=np.arange(frames[0].mean(),frames[-1].mean(),.1)
idx=np.searchsorted(frames[:,1],time,side='right')
idx=np.minimum(idx,len(frames)-1)
time=time[(time>frames[idx,0]) & (time<frames[idx,1])]
# Only samples near the largest possible limb can affect these tests.
x=hakos['p'][0]+time*hakos['v'][0];y=hakos['p'][1]+time*hakos['v'][1]
near=(np.abs(x)<=max(abs(v) for v in axes[0])+max(axes[2]))
x,y=x[near],y[near]
n=exact=sampled=agree=0
for m in itertools.product(*axes):
    f,g,a,b,angle=m
    if a<b or (a==b and angle!=axes[4][0]) or any(assess(s,m) for s in stations[:-1]):
        continue
    n+=1
    co,si=math.cos(math.radians(angle)),math.sin(math.radians(angle))
    xx,yy=x-f,y-g
    hit=np.any(((xx*co+yy*si)/a)**2+((-xx*si+yy*co)/b)**2<=1)
    ruled_out=bool(assess(hakos,m))
    exact+=ruled_out
    sampled+=int(hit)
    agree+=int(hit==ruled_out)
print(f"Hakos frames={len(frames)} positive_family={n} exact_excluded={exact} sampled_excluded={sampled} agreed={agree}/{n}")
assert 0<exact<n and agree/n>.99

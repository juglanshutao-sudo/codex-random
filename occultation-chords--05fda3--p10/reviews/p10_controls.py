from pathlib import Path
import csv, json, math, copy, itertools
from datetime import datetime
from chords import load_event,assess
s=json.loads(Path('examples/chariklo.json').read_text());epoch=datetime.fromisoformat(s['epoch_utc'])
refs={r['station']:r for r in csv.DictReader(open('examples/sora-contacts.csv'))};anchors={r['station']:r for r in csv.DictReader(open('examples/sora-anchors.csv'))}
def dt(t):return (datetime.fromisoformat(t)-epoch).total_seconds()
def pv(ts,x,y):
 v=[(b-a)/(ts[1]-ts[0]) for a,b in zip(x,y)];return [a-b*ts[0] for a,b in zip(x,v)],v
def screen(raw):
 axes,stations,_=load_event(raw);p=set();a=set()
 for m in itertools.product(*axes):
  if m[2]<m[3] or (m[2]==m[3] and m[4]!=axes[4][0]):continue
  if any(assess(st,m) for st in stations[:-1]):continue
  p.add(m)
  if not assess(stations[-1],m):a.add(m)
 return p,a
alt=copy.deepcopy(s)
for st in alt['stations']:
 r=anchors[st['id']]; x,y=([float(r[f'{k}{j}_km']) for k in ('f','g')] for j in (0,1)); p,v=pv([dt(r['utc0']),dt(r['utc1'])],x,y);print('geometry',st['id'],'p diff km',math.dist(p,st['fg_km']),'v diff km/s',math.dist(v,st['relative_km_s']))
 if st['kind']=='positive':
  r=refs[st['id']]; x,y=([float(r[f'{k}_{j}']) for j in ('f','g')] for k in ('ingress','egress')); st['fg_km'],st['relative_km_s']=pv(list(map(dt,st['contacts_utc'])),x,y)
for sigma in [3,1]:
 if sigma==1:
  for raw in (s,alt):
   for st in raw['stations'][:-1]:st['tolerance_s']=[x/3 for x in st['tolerance_s']]
 p,a=screen(s);q,b=screen(alt);print(sigma,'long chord',len(p),len(a),'contact-local',len(q),len(b),'allowed intersect',len(a&b),'lost',len(a-b),'added',len(b-a))
# independent closed-form circle and time shift on a single live camera
r=json.loads(Path('examples/mirror.json').read_text()); north=r['stations'][1];north['live_s']=[[3,3.5]];north['clock_add_s']=0
for shift in (0,-.5,1):
 north['clock_add_s']=shift; _,st,_=load_event(r);print('North',shift,'roots [-3,3], exposure',st[1]['frames'],'decision',assess(st[1],(0,3,5,5,0)) or 'allowed')

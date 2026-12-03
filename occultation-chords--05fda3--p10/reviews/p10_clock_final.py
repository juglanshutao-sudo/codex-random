import json,math,copy
from fractions import Fraction as F
from pathlib import Path
from clock_profile import group_profile
from chords import load_event,assess
s=load_event(json.load(open('examples/clock-lab.json')))[1]
def inside(t,intervals):return any((t>a or (t==a and l)) and (t<b or (t==b and r)) for a,b,l,r in intervals)
checked=0
for a in (1,2,3,4):
 m=(0,0,a,1,0);intervals=group_profile(s,m,(-3,3))['allowed'];delta={i/64 for i in range(-192,193)}
 for bound in {x for seg in intervals for x in seg[:2]}:delta.update([math.nextafter(bound,-math.inf),math.nextafter(bound,math.inf)])
 for d in delta:
  t=F.from_float(d);pos=abs(-a-(-2+t))<=3 and abs(a-(2+t))<=3
  span=max(0,min(F(a),F(1,4)+t)-max(F(-a),F(-1,4)+t));assert inside(d,intervals)==(-3<=t<=3 and pos and span<F(1,2));checked+=1
print('exact-fraction, incl ULP +/-',checked)
# Every camera separately admits a correction; two on the same oscillator conflict.
p=s[0].copy();p.update(id='camera-a',obs=[-3,1],err=[0,0]);q=p.copy();q.update(id='camera-b',obs=[-1,3]);m=(0,0,2,1,0)
for sts in ([p],[q],[p,q]):print([i['id'] for i in sts],group_profile(sts,m,(-2,2))['allowed'])
# Positive limb and 0s tolerance on exact 3-4-5 crossing on North.
north=load_event(json.load(open('examples/mirror.json')))[1][1];north.update(kind='positive',obs=[-3,3],err=[0,0]);print('3-4-5 positive',assess(north,(0,3,5,5,0)),group_profile([north],(0,3,5,5,0),(0,0))['allowed'])

"""Run from the frozen Queue Lens root. The archive oracle does not call project code."""
from collections import Counter
import csv,io,zipfile,json,math,statistics
from pathlib import Path
d=Path('evidence/study')
rows=list(csv.DictReader((d/'replicates.csv').open()))
hrows=list(csv.DictReader((d/'histograms.csv').open()))
hs={(r['condition'],int(r['seed']),r['window'],int(r['occupancy'])):(int(r['arrivals']),float(r['duration'])) for r in hrows}
maxerr=0.; maxdur=0.; arrivals_checked=states=0; clips=0
with zipfile.ZipFile(d/'traces.zip') as z:
 for f in rows:
  cond,seed,window=f['condition'],int(f['seed']),f['window']
  u,v=float(f['start']),float(f['end'])
  jobs=list(csv.DictReader(io.StringIO(z.read(f'{cond}-{seed}.csv').decode())))
  events=[]; finish=0
  for j,r in enumerate(jobs):
   a=float(r['arrival']); s=float(r['service'])
   if a>=v: break
   finish=max(a,finish)+s
   events.extend(((a,1,j),(finish,-1,j)))
  elapsed=Counter(); pre=Counter(); active=0; last=0
  for t,change,j in sorted(events):
   elapsed[active]+=max(0.,min(v,t)-max(u,last))
   if t>=v:break
   if change>0 and t>=u:pre[active]+=1
   active+=change;last=t
  else:elapsed[active]+=max(0.,v-max(u,last))
  for k in elapsed.keys()|pre.keys():
   n,dt=hs.get((cond,seed,window,k),(0,0.))
   assert pre[k]==n
   maxdur=max(maxdur,abs(elapsed[k]-dt));states+=1
  total=sum(pre.values())
  arrivals_checked+=total; clips+=1
  clock=1-elapsed[0]/(v-u); assert total==int(f['arrival_count'])
  if total:
   arrive=1-pre[0]/total
   maxerr=max(maxerr,abs(clock-float(f['time_busy'])),abs(arrive-float(f['arrival_busy'])),abs(arrive-clock-float(f['paired_gap'])))
  else:assert not f['paired_gap']
print('clips',clips,'events observed',arrivals_checked,'state-window combinations',states,'max duration diff',maxdur,'max rate/gap diff',maxerr)
assert maxdur<1e-9 and maxerr<1e-12
import sys
sys.path.insert(0,str(Path.cwd()))
from phase import split_phases
from queue_lens import measure
example=[(0,3),(1,.5),(1,2),(3,1),(5,2.5),(8,4),(8,.5)]
ref=measure(example,1,8)
phase=split_phases(example,1,8,2.5)
print('tied partial window',ref['arrival_count'],ref['paired_gap'],phase['composition_gap'],phase['within_phase_gap'])
assert abs(phase['composition_gap']+phase['within_phase_gap']-ref['paired_gap'])<1e-12

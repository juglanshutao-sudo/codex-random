"""Globally enumerated equal-area wet masks spanning the seam in two different grids."""
from pathlib import Path
import sys, json,subprocess,csv,math
from itertools import combinations
work=Path(sys.argv[1])
def call(src,tgt,name):
 inp=work/(name+'.json');inp.write_text(json.dumps({'source':dict(src,lat=[-90,90]),'target':dict(tgt,lat=[-90,90])}))
 out=work/name;p=subprocess.run([sys.executable,'-B','ledger.py',str(inp),'--out',str(out)],capture_output=True,text=True)
 if p.returncode:print('CLI',p.returncode,p.stderr.strip());return None
 return list(csv.DictReader((out/'cells.csv').open()))
rows=call(dict(lon=[-180,180],wet_fraction=[[.375]],depth_mm=[[16]]),dict(lon=[90,-90,90]),'mask')
scale=4*math.pi*6371000**2/8*.016
obs=[[],[]]
for choice in combinations(range(8),3):
 for j,indices in enumerate(([6,7,0,1],[2,3,4,5])):obs[j].append(sum(i in choice for i in indices)*scale)
for j,row in enumerate(rows):
 ref=(min(obs[j]),sum(obs[j])/len(obs[j]),max(obs[j]))
 result=tuple(float(row[c]) for c in ('lower_m3','volume_m3','upper_m3'))
 print('all 56 supports, target',j,'enumerated',ref,'CLI',result)
 assert all(math.isclose(a,b,rel_tol=1e-13) for a,b in zip(result,ref))
glob=call(dict(lon=[154.7,-25.3,154.7],wet_fraction=[[1,1]],depth_mm=[[1,1]]),dict(lon=[0,360]),'decimal')
if glob is not None:
 volume=float(glob[0]['volume_m3']); print('decimal globe',volume,'analytic',4*math.pi*6371000**2/1000);assert math.isclose(volume,4*math.pi*6371000**2/1000,rel_tol=1e-13)
else:sys.exit(1)
# Enumerate jointly possible volumes for every nonempty set of 4 destination cells.
grid={'source':{'lon':[-180,180],'lat':[-90,90],'wet_fraction':[[.375]],'depth_mm':[[16]]},'target':{'lon':[90,180,-90,0,90],'lat':[-90,90]}}
case=work/'joint.json';case.write_text(json.dumps(grid))
for bits in range(1,16):
 selected=[i for i in range(4) if bits>>i&1]
 region=work/'joint-selection.json';region.write_text(json.dumps([[0,i] for i in selected]))
 raw=subprocess.check_output([sys.executable,'-B','ledger.py',str(case),'--out',str(work/'joint'),'--region',str(region)],text=True)
 got=json.loads(raw)['region']
 cells={a for i in selected for a in ([6,7],[0,1],[2,3],[4,5])[i]}
 values=[len(cells.intersection(c))*scale for c in combinations(range(8),3)]
 ref=min(values),sum(values)/len(values),max(values)
 assert all(math.isclose(expected,got[k],rel_tol=1e-13,abs_tol=.001) for expected,k in zip(ref,['lower_m3','uniform_m3','upper_m3'])),(bits,ref,got)
print('15 joint regions × 56 supports match attainable endpoints and mean; all-cells region',ref)
too_far=call(dict(lon=[154.7,-25.3,154.70001],wet_fraction=[[1,1]],depth_mm=[[1,1]]),dict(lon=[0,360]),'overturn')
assert too_far is None

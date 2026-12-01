"""Run from the frozen Mesh Heat root. Checks primary and novel data with decimal arithmetic."""
from pathlib import Path
from decimal import Decimal as D,getcontext
import csv,json
from collections import defaultdict
getcontext().prec=50
import subprocess
import sys
from tempfile import TemporaryDirectory
def audit(p):
 ref_fluxerr=ref_terr=bad_flux=balance=0.; count=0; rowcount=0
 inp={c['name']:c for c in json.loads((p/'input.json').read_text(),parse_int=D,parse_float=D)['cases']}
 face=defaultdict(list)
 for f in csv.DictReader((p/'faces.csv').open()):face[f['case'],f['method'],f['level']].append(f)
 cs=defaultdict(list)
 for f in csv.DictReader((p/'centres.csv').open()):cs[f['case'],f['method'],f['level']].append(f)
 for r in csv.DictReader((p/'summary.csv').open()):
  key=r['case'],r['method'],r['level']; f=face[key]; centres=cs[key]; spec=inp[r['case']]; left,right=spec['temperatures']
  def resistance(x):
   total=last=D(0)
   for end,k in spec['layers']:
    total+=max(D(0),min(x,end)-last)/k;last=end
   return total
  ref=(left-right)/resistance(spec['layers'][-1][0]); qh=(left-right)/sum(1/D(row['conductance_per_area']) for row in f)
  fluxes=[D(row['flux_W_per_m2']) for row in f]; local=max(abs(a-b) for a,b in zip(fluxes,fluxes[1:])); temp=[left,*[D(row['temperature_K']) for row in centres],right]
  for i,row in enumerate(f):
   flux=D(row['conductance_per_area'])*(temp[i]-temp[i+1]);bad_flux=max(bad_flux,float(abs(flux-fluxes[i])/max(1,abs(qh))))
  ref_fluxerr=max(ref_fluxerr,float(abs(qh-D(r['q_left']))/max(1,abs(qh))),float(abs(ref-D(r['q_reference']))/max(1,abs(ref))))
  ref_terr=max(ref_terr,max(float(abs((left-ref*resistance(D(c['x'])))-D(c['reference_K']))) for c in centres))
  balance=max(balance,float(abs(local-D(r['max_balance']))/max(1,abs(ref))))
  count+=len(f);rowcount+=1
 print(p.name,rowcount,count,'analytic/series relative flux mismatch',ref_fluxerr,'physical centre reference deviation K',ref_terr,'scaled face flux reassembly',bad_flux,'scaled local balance deviation',balance)
 assert max(ref_fluxerr,bad_flux,balance)<1e-9 and ref_terr<1e-9
for name in ('study','barrier'):
    audit(Path('results')/name)
with TemporaryDirectory() as folder:
    data = Path(folder)/'custom.json'
    data.write_text('{"schema":"mesh-heat/1","cases":[{"name":"irregular","layers":[[0.12,0.6],[0.45,12.0],[0.52,0.2],[1.1,8.0]],"temperatures":[-30.0,23.6],"faces":[0,0.01,0.2,0.7,1.1],"mesh_policy":"fit-interfaces","refinements":3},{"name":"irregular-plain","layers":[[0.12,0.6],[0.45,12.0],[0.52,0.2],[1.1,8.0]],"temperatures":[-30.0,23.6],"faces":[0,0.01,0.2,0.7,1.1],"refinements":3}]}')
    target = Path(folder)/'novel'
    subprocess.run([sys.executable,'-B','mesh_heat.py',str(data),'--out',str(target)],check=True)
    audit(target)
    fitted=[row for row in csv.DictReader((target/'summary.csv').open()) if row['case']=='irregular' and row['method']=='harmonic']
    assert [int(row['cells']) for row in fitted]==[7,10,18,34]
    assert all(int(row['missed_layers'])==0 for row in fitted)
    print('custom fitted relative errors', [float(row['rel_flux_error']) for row in fitted])
    assert all(float(row['rel_flux_error'])<1e-9 for row in fitted)


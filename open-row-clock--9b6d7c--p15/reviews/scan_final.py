import csv,io,itertools,json,subprocess,sys
from pathlib import Path
def exhaustive(data,focus,arrival,prefer):
 req=[(i,r['id'],r['row'],arrival if r['id']==focus else r['arrival']) for i,r in enumerate(data['requests'])]
 c=data['costs'];best=None
 for order in itertools.permutations(req):
  t=busy=hits=0;row=None;rank=[];target=None
  for j,(i,name,dest,arr) in enumerate(order):
   start=max(t,arr)
   if start>t and any(q[3]<arr for q in order[j+1:]):break
   hit=dest==row
   rank.append((prefer and not hit,arr,i))
   if best is not None and tuple(rank)>best[0][:j+1]:break
   service=c['RD']+(not hit)*(c['ACT']+(row is not None)*c['PRE'])
   t=start+service;busy+=service;hits+=hit;row=dest
   if name==focus:target=(start-arr,service,t-arr)
  else:
   rank=tuple(rank)
   if best is None or rank<best[0]:best=(rank,[hits,busy,t-busy,t,*target])
 return best[1]
for filename,focus,first,last in [('late','A3',3,35),('mid-idle','r4',7,29)]:
 path=Path('examples')/(filename+'.json');data=json.loads(path.read_text())
 out=subprocess.check_output([sys.executable,'-B','arrival_scan.py',str(path),focus,str(first),str(last),'--csv'],text=True)
 summary=[]
 for row in csv.DictReader(io.StringIO(out)):
  a=int(row['arrival']);wanted={}
  for policy in ['fifo','hit_first']:
   expect=exhaustive(data,focus,a,policy=='hit_first')
   keys=['hits','busy','idle','finish','wait','service','response']
   wanted[policy]=dict(zip(keys,expect))
   assert expect==[int(row[policy+'_'+k]) for k in keys]
  for k in ('hits','busy','idle','finish'):
   assert wanted['hit_first'][k]-wanted['fifo'][k]==int(row['delta_'+k])
  summary.append((a,int(row['delta_finish'])))
 print(filename,len(summary),'fully matched ranges',[(list(group)) for _,group in itertools.groupby(summary,key=lambda x:(x[1]>0)-(x[1]<0))])

import csv, itertools, json, subprocess
from pathlib import Path
from fractions import Fraction
from packing import replay
total=0;steps=0
for n in range(12):
  for items in itertools.product((4,6),repeat=n):
    for history in ((4,), (6,), (4,4,6), (4,4,4,6,6)):
      s=history.count(4); l=history.count(6); r=min(Fraction(l,s),1) if s else Fraction(1)
      loads=[]; small=large=0; rows=replay(history,items)
      for item,frame in zip(items,rows,strict=True):
        fit=[(10-load-item,i) for i,load in enumerate(loads) if load+item<=10]
        index=min(fit)[1] if fit else len(loads)
        if index==len(loads): loads.append(0)
        loads[index]+=item
        small+=int(item==4);large+=int(item==6)
        reserved=int(small*r)
        assert (index+1,10-loads[index],len(loads))==(frame.best_bin,frame.best_remaining,frame.best_count)
        assert frame.reserve_count==max(large,reserved)+(small-reserved+1)//2
      total+=1;steps+=n
print('histories × streams',total,'prefix steps verified',steps)
for name,history,stream in [('mismatch',[6],[4]*12),('matched',[6],[4]*6+[6]*6),('empty',[4],[])]:
  path=Path('..')/(name+'.json');path.write_text(json.dumps(dict(history=history,stream=stream)))
  p=subprocess.run(['python','-B','berth.py','replay','--input',str(path)],capture_output=True,text=True,check=True)
  print(name,p.stdout.splitlines()[1])
rows=list(csv.DictReader(open('../run/raw.csv')))
for seed in range(32):
  for mix in ('1/8','1/4','1/2','3/4'):
    g=[r for r in rows if int(r['seed'])==seed and r['p_large']==mix]
    assert len(g)==2 and len({(r['history_large'],r['small'],r['large'],r['offline'],r['reserve_bins']) for r in g})==1
print('128 matched histogram pairs')

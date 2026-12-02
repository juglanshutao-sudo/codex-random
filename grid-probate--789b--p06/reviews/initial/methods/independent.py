from pathlib import Path
import sys, itertools,csv,json
root=Path.cwd();sys.path.insert(0,str(root))
from geometry import map_slots
def runs(line):
 for filled, group in itertools.groupby(line,lambda pair:pair[1]!='.'):
  cells=[i for i,v in group]
  if filled and len(cells)>=2:yield cells
checked=0
for w,h in ((3,3),(2,4),(1,5),(5,1)):
 for vals in itertools.product('.A',repeat=w*h):
  runs_A=[s for j in range(h) for s in runs([(i,vals[i]) for i in range(j*w,j*w+w)])]
  runs_D=[s for j in range(w) for s in runs([(i,vals[i]) for i in range(j,w*h,w)])]
  mapped=sorted([(s[0],direction,s) for direction,ss in (('A',runs_A),('D',runs_D)) for s in ss])
  numbered=sorted(set(start for start,_,_ in mapped));ids=[str(numbered.index(start)+1)+direction for start,direction,_ in mapped]
  fields=[{'offset':n,'text':str(n)} for n in range(len(mapped))]
  _,seen,valid=map_slots(''.join(vals).encode(),w,h,fields)
  assert valid and [s['id'] for s in seen]==ids
  for j,(_,direction,run) in enumerate(mapped):
   exp=[{'position':run.index(i)+1,'slot':ids[k],'other_position':other.index(i)+1} for i in run for k,(_,d,other) in enumerate(mapped) if d!=direction and i in other]
   assert seen[j]['crossings']==exp and seen[j]['clue_offset']==j
  checked+=1
print('Independent run-length slot and crossing checks:',checked)

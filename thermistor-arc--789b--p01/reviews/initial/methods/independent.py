import csv, itertools, math, pathlib
import numpy as np
root=pathlib.Path.cwd(); data={}; err=0
for row in csv.DictReader((root/'data/omega44006.csv').open()):
 s=row['printed_resistance'];data[int(row['temp_c'])]=float(s.rstrip('K'))*(1000 if s.endswith('K') else 1)
rows=list(csv.DictReader((root/'evidence/v1/default/points.csv').open()))
assert len(rows)==684
for row in rows:
 anchors=list(map(int,row['layout'].split(','))); sh=row['model']=='sh'
 if not sh: anchors=anchors[::2]
 def evaluate(cs,ds):
  x=np.log([data[t]*(1+sign/1000) for t,sign in zip(anchors,cs)]); X=np.column_stack([x**i for i in ((0,1,3) if sh else (0,1))]); w=np.linalg.solve(X,1/(273.15+np.array(anchors))); t=int(row['temp_c']); r=math.log(data[t]*(1+ds/1000)); return 1/sum(a*r**i for a,i in zip(w,((0,1,3) if sh else (0,1))))-273.15-t
 for prefix,cs,ds in [('read',[(0,)*len(anchors)],(-1,1)),('cal',itertools.product((-1,1),repeat=len(anchors)),[0]),('joint',itertools.product((-1,1),repeat=len(anchors)),(-1,1))]:
  v=[evaluate(c,d) for c in cs for d in ds]; err=max(err,abs(min(v)-float(row[prefix+'_lo_c'])),abs(max(v)-float(row[prefix+'_hi_c'])))
print('rows',len(rows),'max deviation of six limit columns (C)',err);assert err<1e-8

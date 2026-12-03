import copy,json,sys
from pathlib import Path
sys.path.insert(0,'src')
import numpy as np
from render import load_materials,project
s=json.loads(Path('score.json').read_text());dry,_=load_materials(s,Path('materials'));fs=s['sample_rate'];t=np.arange(fs*15)/fs
def db(a,b):return 10*np.log10(np.mean(a*a)/np.mean(b*b))
for moving,closure in [(1,1),(0,1),(1,0),(0,0)]:
 q=copy.deepcopy(s)
 if not moving:q['frames']['train']=[[0,0,0],[15,0,0]]
 if not closure:
  for ev in q['events']:ev['side']='threshold'
 for name,ab,lo,hi in [('steps','AB',10.3,13.5),('wheels','BA',13.5,14.8)]:
  e=next(e for e in q['events'] if e['id']==name)
  near,far=[project(q,e,q['listeners'][l],dry[name],t)[int(fs*lo):int(fs*hi)] for l in ab]
  print('train-motion',moving,'door',closure,name,ab,round(db(near,far),2),'mono',round(db(near.mean(axis=1),far.mean(axis=1)),2))
for name,lo,hi in [('steps',.1,3.2),('steps',10.3,13.5),('buckle',4,5.45),('door',7,8.22),('wheels',13.5,14.8)]:
 e=next(e for e in s['events'] if e['id']==name)
 for l in 'AB':
  a=project(s,e,s['listeners'][l],dry[name],t)[int(fs*lo):int(fs*hi)];print(name,lo,hi,l,'R-L dB',round(db(a[:,1],a[:,0]),2))
q=copy.deepcopy(s);q['frames']=[];Path('bad.json').write_text(json.dumps(q))

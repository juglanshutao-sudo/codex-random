import copy,json,subprocess,sys
from pathlib import Path
sys.path.insert(0,str(Path('tests').resolve()))
from certificate import verify,CertificateError
def leaves(obj,path=()):
 if isinstance(obj,dict):
  for k,v in obj.items(): yield from leaves(v,path+(k,))
 elif isinstance(obj,list):
  if not obj:yield path,obj
  for i,v in enumerate(obj):yield from leaves(v,path+(i,))
 else:yield path,obj
def replacement(v):
 if v is None:return []
 if isinstance(v,list):return [0]
 if type(v) is int:return True if v==1 else v+1
 return v+'#'
def reject(data,obj):
 try:verify(data,obj)
 except CertificateError as e:return str(e).split(': got')[0]
 raise AssertionError('unexpected pass')
counts=[]
for filename,data in [('branch',dict(h=[2,1,3,4],v=[3,2,1,4],sheet=1,x='1/2',y='1/3',dx=-2,dy=-2)),('vertex',dict(h=[2,1,3,4],v=[3,2,1,4],sheet=1,x='1/4',y='3/4',dx=-4,dy=4))]:
 raw=subprocess.check_output([sys.executable,'-B','voyage.py','-'],input=json.dumps(data),text=True)
 cert=json.loads(raw);verify(data,cert);count=0
 for path,orig in leaves(cert):
  edit=copy.deepcopy(cert);p=edit
  for key in path[:-1]:p=p[key]
  p[path[-1]]=replacement(orig)
  got=reject(data,edit);assert got!=None;count+=1
 for key in cert:
  edit=copy.deepcopy(cert);del edit[key];reject(data,edit);count+=1
 edit=copy.deepcopy(cert);edit['components'][1]['injected']=0;reject(data,edit);count+=1
 # Self-consistent relabeling: all public references to vertex 1 and 2 move together.
 edit=copy.deepcopy(cert);swap=lambda n:{1:2,2:1}.get(n,n)
 for v in edit['vertices']:v['id']=swap(v['id'])
 for c in edit['components']:c['vertices']=list(map(swap,c['vertices']))
 if edit['vertex']:edit['vertex']['class']=swap(edit['vertex']['class'])
 reject(data,edit);count+=1
 print(filename,len(cert['segments']),'segments,',count,'alterations rejected');counts.append(count)
print('total',sum(counts))

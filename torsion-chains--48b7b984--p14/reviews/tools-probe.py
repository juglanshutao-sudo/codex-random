"""Use SymPy integer normal forms and independent lattice indices to verify public CLI results."""
from pathlib import Path
from math import prod
from random import Random
import copy,json,subprocess as sp,sys,tempfile
from sympy import Matrix,ZZ,eye,zeros
from sympy.matrices.normalforms import smith_normal_form
snap=Path(sys.argv[1]).resolve()
def diag(m):
 if not m.rows or not m.cols:return []
 return [abs(int(x)) for x in smith_normal_form(m,domain=ZZ).diagonal() if x]
def cert_for(data,inputfile):
 inputfile.write_text(json.dumps(data))
 return sp.run([sys.executable,'-B',snap/'chains.py',inputfile],capture_output=True,text=True)
def bouquet(M,z):
 names=['e'+str(i) for i in range(M.rows)]
 return dict(vertices=['o'],edges=[[e,'o','o'] for e in names],faces=[dict(id=f'f{j}',at='o',
  walk=[('+' if M[i,j]>=0 else '-')+names[i] for i in range(M.rows) for _ in range(abs(M[i,j]))]) for j in range(M.cols)],
  query={n:int(v) for n,v in zip(names,z)})
def replay(cert):
 m=len(cert['chords']); n=len(cert['face_order']);U=eye(m);V=eye(n)
 for k,*args in cert['operations']:
  i=args[0];row=k.startswith('row');x=eye(m if row else n)
  if k.endswith('neg'):x[i,i]=-1
  elif k.endswith('swap'):x.row_swap(i,args[1])
  else:
   j,v=args[1:]
   if row:x[i,j]=v
   else:x[j,i]=v
  assert abs(x.det())==1
  if row:U=x*U
  else:V=V*x
 A=Matrix(m,n,[v for line in cert['relation_matrix'] for v in line]);D=U*A*V
 assert D==Matrix(m,n,lambda i,j:cert['diagonal'][i] if i==j and i<len(cert['diagonal']) else 0)
 return A
def check(root, data, title, expected=None):
 path=root/'input.json';proof=root/'proof.json';res=cert_for(data,path);res.check_returncode()
 proof.write_text(res.stdout);cert=json.loads(res.stdout)
 v=sp.run([sys.executable,'-B',snap/'check.py',path,proof],capture_output=True,text=True);v.check_returncode()
 A=replay(cert);q=Matrix(len(cert['chords']),1,cert['cycle_coordinates']);d=diag(A);dq=diag(A.row_join(q))
 k=None if len(dq)>len(d) else prod(d)//prod(dq);assert k==cert['order']
 assert d==cert['diagonal']
 if expected:assert (cert['group']['free_rank'],cert['group']['torsion'],k)==expected
 if k is not None:
  fill=cert['filling']
  for edge,_,_ in data['edges']:
   bd=sum(fill.get(f['id'],0)*(f['walk'].count('+'+edge)-f['walk'].count('-'+edge)) for f in data['faces'])
   assert bd==k*data['query'].get(edge,0)
 print(title,'free',cert['group']['free_rank'],'torsion',cert['group']['torsion'],'order',k,'ops',len(cert['operations']))
 return cert
with tempfile.TemporaryDirectory() as tmp:
 root=Path(tmp)
 for name,expect in [('circle',(1,[],None)),('disk',(0,[],1)),('torus',(2,[],None)),('projective-plane',(0,[2],2)),('mixed-4-6',(0,[2,12],12))]:
  data=json.loads((snap/'examples'/(name+'.json')).read_text())
  c=check(root,data,name,expect)
 for key in ('order','filling','operations'):
  modified=copy.deepcopy(c)
  if key=='order':
   modified['order']*=2;modified['filling']={key:2*v for key,v in modified['filling'].items()}
  elif key=='filling':modified['filling']['F']+=1
  else:modified['operations'].append(['row_add',0,0,2])
  proof=root/'bad.json';proof.write_text(json.dumps(modified))
  result=sp.run([sys.executable,'-B',snap/'check.py',root/'input.json',proof],text=True,capture_output=True)
  assert result.returncode==2
  print(key,'tamper rejected:',result.stderr.strip())
 klein=dict(vertices=['o'],edges=[['a','o','o'],['b','o','o']],faces=[dict(id='F',at='o',walk=['+a','+b','-a','+b'])],query={'b':1})
 check(root,klein,'Hatcher Klein bottle b',(1,[2],2))
 klein['query']={'a':1};check(root,klein,'Hatcher Klein bottle a',(1,[2],None))
 rng=Random(1716)
 for m,n in [(2,3),(4,3),(4,4),(5,7),(6,4)]:
  M=Matrix(m,n,[rng.randint(-3,3) for _ in range(m*n)])
  check(root,bouquet(M,[rng.randint(-3,3) for _ in range(m)]),f'matrix {m}x{n}')
 for m in (8,10,12,14,16,18,20,22):
  rng=Random(1416)
  a=Matrix(m,m,[rng.randint(-3,3) for _ in range(m*m)])
  obs=cert_for(bouquet(a,[1]*m),root/'input.json')
  print('dense input seed 1416 dimension',m,'walk steps',sum(map(abs,a)),'exit',obs.returncode,'max invariant bits',max(x.bit_length() for x in diag(a)),'message',obs.stderr.strip())
  if m==18:
   for order in [list(reversed(range(m))), list(range(1,m))+[0],list(range(0,m,2))+list(range(1,m,2))]:
    equivalent=bouquet(a,[1]*m)
    equivalent['faces']=[equivalent['faces'][j] for j in order]
    rerun=cert_for(equivalent,root/'input.json')
    print('same 18x18 reordered faces',order[:3],'exit',rerun.returncode)
    if rerun.returncode==0:
     z=root/'proof.json';z.write_text(rerun.stdout)
     sp.run([sys.executable,'-B',snap/'check.py',root/'input.json',z],check=True,capture_output=True)
     print('permuted successful certificate reopens:',json.loads(rerun.stdout)['group'])
     break

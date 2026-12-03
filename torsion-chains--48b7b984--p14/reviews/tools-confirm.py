"""Face permutations, lattice truth, direct filling, replay, and explicit refusal on budget exhaustion."""
from pathlib import Path
import json,math,random,subprocess as sp,sys,tempfile
from sympy import Matrix,ZZ
from sympy.matrices.normalforms import smith_normal_form

snap=Path(sys.argv[1]).resolve()
rng=random.Random(21276)
def make(n,transpose=False):
 gen=random.Random(1416)
 A=Matrix(n,n,[gen.randint(-3,3) for _ in range(n*n)])
 M=A.T if transpose else A
 edges=[f'e{i}' for i in range(n)]
 faces=[dict(id=f'f{j}',at='o',walk=[('+' if M[i,j]>=0 else '-')+edges[i] for i in range(n) for _ in range(abs(M[i,j]))]) for j in range(n)]
 return M,dict(vertices=['o'],edges=[[e,'o','o'] for e in edges],faces=faces,query={e:1 for e in edges})
def solve(t,data):
 ip=t/'in.json';ip.write_text(json.dumps(data))
 z=sp.run([sys.executable,'-B',snap/'chains.py','--stats',ip],capture_output=True,text=True)
 return ip,z
def oracle(M):
 ds=[abs(int(v)) for v in smith_normal_form(M,domain=ZZ).diagonal() if v]
 coeff=M.inv()*Matrix.ones(M.rows,1)
 k=math.lcm(*(int(v.q) for v in coeff))
 return ds,k,[int(k*v) for v in coeff]
def replay(M,cert,face_order):
 A=[[int(M[i,j]) for j in face_order] for i in range(M.rows)]
 assert A==cert['relation_matrix'] and cert['face_order']==[f'f{i}' for i in face_order]
 for kind,i,*args in cert['operations']:
  if kind.startswith('col'):A=[list(row) for row in zip(*A)]
  if kind.endswith('add'):
   j,k=args;assert i!=j and type(k) is int;A[i]=[x+k*y for x,y in zip(A[i],A[j])]
  elif kind.endswith('swap'):
   j,=args;assert i!=j;A[i],A[j]=A[j],A[i]
  else:
   assert kind.endswith('neg');A[i]=[-v for v in A[i]]
  if kind.startswith('col'):A=[list(row) for row in zip(*A)]
 d=cert['diagonal']
 assert A==[[d[i] if i==j else 0 for j in range(M.cols)] for i in range(M.rows)]
with tempfile.TemporaryDirectory() as temp:
 t=Path(temp)
 for n,transpose in [(18,False),(20,True),(18,True)]:
  M,obj=make(n,transpose);diag,expected_k,expected_fill=oracle(M)
  original=obj['faces'][:]
  perms=[list(range(n)),list(reversed(range(n))),list(range(4,n))+list(range(4))]
  for _ in range(2):
   arr=list(range(n));rng.shuffle(arr);perms.append(arr)
  for perm in perms:
   obj['faces']=[original[j] for j in perm]
   ip,z=solve(t,obj);attempts=json.loads(z.stderr.strip().splitlines()[-1])['attempts']
   assert sum(a['ordering_reserve']+a['reduction_operations'] for a in attempts)<=8192
   if (n,transpose)==(18,True):
    assert z.returncode==2 and not z.stdout and len(attempts)==3
    assert all(a['outcome']=='resource_limit' and a['peak_bits']>768 for a in attempts)
   else:
    z.check_returncode();cert=json.loads(z.stdout);proof=t/'proof.json';proof.write_text(z.stdout)
    check=sp.run([sys.executable,'-B',snap/'check.py',ip,proof],capture_output=True,text=True,check=True)
    assert json.loads(check.stdout)['minimal_positive_order']==cert['order']==expected_k
    assert diag==cert['diagonal'] and cert['group']['torsion']==[d for d in diag if d>1]
    assert [cert['filling'].get(f'f{i}',0) for i in range(n)]==expected_fill
    replay(M,cert,perm)
    assert len(cert['operations'])<=8192 and attempts[-1]['peak_bits']<=768
   print(n,'transpose',transpose,'first face',perm[0],'exit',z.returncode,'independent order',expected_k,'strategy/peak',[(a['strategy'],a['peak_bits']) for a in attempts])
 # Same walk covers the exact signed-count boundary, then exceeds it by one.
 data=dict(vertices=['o'],edges=[['e','o','o']],faces=[dict(id='F',at='o',walk=['+e']*8192)],query={'e':1})
 ip,z=solve(t,data);z.check_returncode();assert json.loads(z.stdout)['order']==8192
 data['faces'][0]['walk'].append('+e')
 ip,z=solve(t,data);assert z.returncode==2 and not z.stdout
 print('8192-step face order 8192; 8193-step input refused with no certificate')
